import uuid

from backend.models.chat_models import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    OpenAIChatCompletionRequest,
    OpenAIChatCompletionResponse,
    OpenAIChoice,
)
from backend.services.audio_service import audio_service
from backend.services.file_service import file_service
from backend.services.image_service import image_service
from backend.services.memory_service import memory_service
from backend.services.mws_client import mws_client
from backend.services.router_service import router_service
from backend.services.web_service import web_service


SYSTEM_PROMPT = (
    "Ты TraceDriven GPTHub, единый AI-ассистент в корпоративном чате. "
    "Отвечай по-русски, учитывай контекст диалога и явно используй приложенные файлы, ссылки, "
    "аудио или изображения, если они есть."
)


class ChatService:
    async def handle_chat(self, request: ChatRequest) -> ChatResponse:
        decision = router_service.decide(request)
        if decision.selected_mode == "image_generation":
            return await self._handle_image_generation(request, decision)
        if decision.selected_mode == "image_analysis":
            return await self._handle_image_analysis(request, decision)

        context_text = await self._build_context(request, decision.selected_mode, decision.selected_model)
        memory_context = memory_service.get_context(request.session_id)

        user_content = self._compose_user_content(request.message, context_text)
        messages = [ChatMessage(role="system", content=SYSTEM_PROMPT), *memory_context]
        messages.append(ChatMessage(role="user", content=user_content))

        response_model = mws_client.default_model if decision.selected_mode == "audio" else decision.selected_model
        response = await mws_client.chat_completion(messages, response_model)

        memory_service.append(request.session_id, "user", user_content)
        memory_service.append(request.session_id, "assistant", response)

        return ChatResponse(
            selected_mode=decision.selected_mode,
            selected_model=response_model,
            reason=decision.reason,
            memory_used=bool(memory_context),
            response=response,
        )

    async def handle_openai_chat_completion(self, request: OpenAIChatCompletionRequest):
        latest_user_message = self._latest_user_message(request)
        chat_request = ChatRequest(
            message=latest_user_message,
            session_id=request.session_id or f"openwebui-{uuid.uuid4().hex}",
            selected_model=request.model or "auto",
        )
        decision = router_service.decide(chat_request)
        context_text = await self._build_context(chat_request, decision.selected_mode, decision.selected_model)
        messages = [ChatMessage(role="system", content=SYSTEM_PROMPT)]

        for message in request.messages:
            if message.role in {"system", "user", "assistant"}:
                messages.append(ChatMessage(role=message.role, content=message.as_text()))

        if context_text:
            messages.append(ChatMessage(role="user", content=f"Дополнительный контекст:\n{context_text}"))

        assistant_text = await mws_client.chat_completion(
            messages,
            decision.selected_model,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )

        if request.stream:
            # OpenWebUI can work without streaming; returning a normal completion keeps the adapter simple.
            pass

        return OpenAIChatCompletionResponse(
            model=decision.selected_model,
            choices=[
                OpenAIChoice(
                    message={
                        "role": "assistant",
                        "content": assistant_text,
                    }
                )
            ],
        )

    async def _build_context(self, request: ChatRequest, selected_mode: str, selected_model: str) -> str:
        if selected_mode == "file_analysis":
            return file_service.extract_text(request.attachments)
        if selected_mode == "web":
            url = router_service.extract_url(request)
            if url:
                return await web_service.fetch_text(url)
            if router_service.is_search_request(request.message):
                return await web_service.search_text(request.message)
            return ""
        if selected_mode == "audio":
            transcription = await audio_service.transcribe(request.attachments, model=selected_model)
            if transcription:
                return f"Расшифровка аудио:\n{transcription}"
            return ""
        if selected_mode == "image_analysis":
            return ""
        return ""

    async def _handle_image_analysis(self, request: ChatRequest, decision) -> ChatResponse:
        memory_context = memory_service.get_context(request.session_id)
        analysis = await image_service.describe(request.message, request.attachments, model=decision.selected_model)
        response = analysis or "Изображение получено, но VLM не вернул текстовый анализ."

        memory_service.append(request.session_id, "user", request.message)
        memory_service.append(request.session_id, "assistant", response)

        return ChatResponse(
            selected_mode=decision.selected_mode,
            selected_model=decision.selected_model,
            reason=decision.reason,
            memory_used=bool(memory_context),
            response=response,
        )

    async def _handle_image_generation(self, request: ChatRequest, decision) -> ChatResponse:
        memory_context = memory_service.get_context(request.session_id)
        artifacts = await mws_client.generate_image(request.message, model=decision.selected_model)
        successful = [artifact for artifact in artifacts if artifact.get("url") or artifact.get("data_base64")]

        if successful:
            lines = ["Изображение сгенерировано."]
            for artifact in successful:
                if artifact.get("url"):
                    lines.append(f"![generated image]({artifact['url']})")
                elif artifact.get("data_base64"):
                    lines.append("Изображение получено в base64 и приложено в artifacts.")
            response = "\n\n".join(lines)
        else:
            response = artifacts[0].get("message", "Не удалось сгенерировать изображение.") if artifacts else "Не удалось сгенерировать изображение."

        memory_service.append(request.session_id, "user", request.message)
        memory_service.append(request.session_id, "assistant", response)

        return ChatResponse(
            selected_mode=decision.selected_mode,
            selected_model=decision.selected_model,
            reason=decision.reason,
            memory_used=bool(memory_context),
            response=response,
            artifacts=artifacts,
        )

    def _compose_user_content(self, message: str, context_text: str) -> str:
        if not context_text:
            return message
        return f"{message}\n\nКонтекст для анализа:\n{context_text}"

    def _latest_user_message(self, request: OpenAIChatCompletionRequest) -> str:
        for message in reversed(request.messages):
            if message.role == "user":
                return message.as_text()
        return request.messages[-1].as_text() if request.messages else ""


chat_service = ChatService()
