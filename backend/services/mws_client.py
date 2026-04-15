import os
from typing import Any

import httpx

from backend.models.chat_models import Attachment, ChatMessage, OpenAIModel, OpenAIModelsResponse


class MWSClient:
    def __init__(self):
        self.api_key = os.getenv("MWS_GPT_API_KEY", "")
        self.base_url = os.getenv("MWS_GPT_BASE_URL", "").rstrip("/")
        self.timeout = float(os.getenv("MWS_GPT_TIMEOUT", "60"))
        self.default_model = os.getenv("DEFAULT_MODEL", "mws-gpt-alpha")
        self.image_model = os.getenv("IMAGE_MODEL", "qwen2.5-vl")
        self.audio_model = os.getenv("AUDIO_MODEL", "whisper-turbo-local")
        self.image_generation_model = os.getenv("IMAGE_GENERATION_MODEL", "qwen-image")

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.base_url)

    async def chat_completion(
        self,
        messages: list[ChatMessage],
        model: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        if not self.configured:
            return self._offline_response(messages, model)

        payload: dict[str, Any] = {
            "model": model if model not in {"auto", "vlm", "whisper"} else self.default_model,
            "messages": [message.model_dump() for message in messages],
        }
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        headers = {"Authorization": f"Bearer {self.api_key}"}

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self._url("/chat/completions"),
                    json=payload,
                    headers=headers,
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            return f"MWS GPT сейчас недоступен: {exc}. Запрос обработан оркестратором, но ответ модели не получен."

        data = response.json()
        return (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
            or "MWS GPT вернул пустой ответ."
        )

    async def chat_completion_raw(
        self,
        messages: list[dict[str, Any]],
        model: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        if not self.configured:
            latest = messages[-1].get("content", "") if messages else ""
            return (
                "MWS GPT не настроен. Orchestrator подготовил multimodal-запрос "
                f"для модели `{model}`. Последний контент: {str(latest)[:500]}"
            )

        payload: dict[str, Any] = {"model": model, "messages": messages}
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self._url("/chat/completions"),
                    json=payload,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
                response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            body = exc.response.text[:800] if exc.response is not None else ""
            return f"MWS GPT multimodal-вызов недоступен: {exc}. Детали: {body}"
        except httpx.HTTPError as exc:
            return f"MWS GPT multimodal-вызов недоступен: {exc}."

        data = response.json()
        return (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
            or "MWS GPT вернул пустой multimodal-ответ."
        )

    async def transcribe_audio(self, attachment: Attachment, model: str | None = None) -> str:
        model = model or self.audio_model
        if not self.configured:
            return (
                f"ASR fallback: аудиофайл `{attachment.filename}` получен, "
                f"но MWS GPT не настроен. Целевая модель: `{model}`."
            )

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self._url("/audio/transcriptions"),
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    data={"model": model},
                    files={
                        "file": (
                            attachment.filename,
                            attachment.bytes_content,
                            attachment.content_type or "application/octet-stream",
                        )
                    },
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            return (
                f"ASR-вызов MWS GPT недоступен для файла `{attachment.filename}`: {exc}. "
                "Проверьте доступ ключа к Whisper audio модели."
            )

        data = response.json()
        return data.get("text") or data.get("transcription") or str(data)

    async def generate_image(self, prompt: str, model: str | None = None) -> list[dict[str, str]]:
        model = model or self.image_generation_model
        if not self.configured:
            return [
                {
                    "type": "image_generation_fallback",
                    "model": model,
                    "prompt": prompt,
                    "message": "MWS GPT не настроен, изображение не сгенерировано.",
                }
            ]

        payload = {"model": model, "prompt": prompt, "n": 1, "size": "1024x1024"}

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self._url("/images/generations"),
                    json=payload,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            return [
                {
                    "type": "image_generation_error",
                    "model": model,
                    "prompt": prompt,
                    "message": f"Text-to-image вызов MWS GPT недоступен: {exc}.",
                }
            ]

        data = response.json()
        artifacts: list[dict[str, str]] = []
        for item in data.get("data", []):
            if item.get("url"):
                artifacts.append({"type": "image_url", "model": model, "url": item["url"]})
            elif item.get("b64_json"):
                artifacts.append({"type": "image_base64", "model": model, "data_base64": item["b64_json"]})
        return artifacts or [{"type": "image_generation_response", "model": model, "message": str(data)}]

    async def list_models(self) -> OpenAIModelsResponse:
        fallback = OpenAIModelsResponse(
            data=[
                OpenAIModel(id="auto"),
                OpenAIModel(id=self.default_model),
                OpenAIModel(id=self.image_model),
                OpenAIModel(id=self.audio_model),
                OpenAIModel(id=self.image_generation_model),
            ]
        )
        if not self.configured:
            return fallback

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    self._url("/models"),
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
                response.raise_for_status()
        except httpx.HTTPError:
            return fallback

        data = response.json()
        models = [OpenAIModel(id=item["id"]) for item in data.get("data", []) if item.get("id")]
        return OpenAIModelsResponse(data=models or fallback.data)

    def _offline_response(self, messages: list[ChatMessage], model: str) -> str:
        user_messages = [message.content for message in messages if message.role == "user"]
        latest = user_messages[-1] if user_messages else ""
        return (
            "MWS GPT не настроен: заполните MWS_GPT_API_KEY и MWS_GPT_BASE_URL в .env. "
            f"Оркестратор выбрал модель `{model}` и подготовил контекст запроса. "
            f"Последний запрос: {latest[:500]}"
        )

    def _url(self, path: str) -> str:
        if self.base_url.endswith("/v1"):
            return f"{self.base_url}{path}"
        return f"{self.base_url}/v1{path}"


mws_client = MWSClient()
