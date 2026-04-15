import re
import os

from backend.models.chat_models import Attachment, ChatRequest, RouteDecision


class RouterService:
    def decide(self, request: ChatRequest) -> RouteDecision:
        mode = self._detect_mode(request)
        model = self._select_model(request.selected_model, mode)
        reason = self._reason(request, mode)
        return RouteDecision(selected_mode=mode, selected_model=model, reason=reason)

    def _detect_mode(self, request: ChatRequest):
        if self.is_image_generation_request(request.message):
            return "image_generation"
        if self._has_image(request.attachments) or request.input_type == "image":
            return "image_analysis"
        if self._has_audio(request.attachments) or request.input_type == "audio":
            return "audio"
        if request.attachments or request.input_type == "file":
            return "file_analysis"
        if request.url or self._extract_url(request.message) or self.is_search_request(request.message):
            return "web"
        return "llm"

    def _select_model(self, selected_model: str, mode: str) -> str:
        if selected_model and selected_model != "auto":
            return selected_model
        return {
            "llm": os.getenv("DEFAULT_MODEL", "mws-gpt-alpha"),
            "file_analysis": os.getenv("DEFAULT_MODEL", "mws-gpt-alpha"),
            "web": os.getenv("DEFAULT_MODEL", "mws-gpt-alpha"),
            "image_analysis": os.getenv("IMAGE_MODEL", "qwen2.5-vl"),
            "image_generation": os.getenv("IMAGE_GENERATION_MODEL", "qwen-image"),
            "audio": os.getenv("AUDIO_MODEL", "whisper-turbo-local"),
        }[mode]

    def _reason(self, request: ChatRequest, mode: str) -> str:
        if mode == "image_analysis":
            return "Выбран VLM-сценарий: входной тип или вложение распознано как изображение."
        if mode == "image_generation":
            return "Выбран text-to-image сценарий: пользователь просит создать изображение."
        if mode == "audio":
            return "Выбран audio-сценарий: входной тип или вложение распознано как аудио."
        if mode == "file_analysis":
            return "Выбран анализ файла: в запросе есть вложение или input_type=file."
        if mode == "web":
            if request.url or self._extract_url(request.message):
                return "Выбран web-сценарий: в запросе указана ссылка."
            return "Выбран web-search сценарий: запрос похож на поиск информации в интернете."
        return "Выбран LLM-сценарий: специальных вложений или ссылок не найдено."

    def extract_url(self, request: ChatRequest) -> str | None:
        return request.url or self._extract_url(request.message)

    def _extract_url(self, text: str) -> str | None:
        match = re.search(r"https?://[^\s)>\]]+", text or "")
        return match.group(0) if match else None

    def is_search_request(self, text: str) -> bool:
        normalized = (text or "").strip().lower()
        return normalized.startswith(
            (
                "найди ",
                "поищи ",
                "поиск ",
                "загугли ",
                "search ",
                "find ",
                "look up ",
            )
        ) or " в интернете" in normalized

    def is_image_generation_request(self, text: str) -> bool:
        normalized = (text or "").strip().lower()
        triggers = (
            "сгенерируй изображение",
            "сгенерируй картинку",
            "создай изображение",
            "создай картинку",
            "нарисуй",
            "generate image",
            "create image",
        )
        return any(trigger in normalized for trigger in triggers)

    def _has_image(self, attachments: list[Attachment]) -> bool:
        return any((a.content_type or "").startswith("image/") for a in attachments)

    def _has_audio(self, attachments: list[Attachment]) -> bool:
        return any((a.content_type or "").startswith("audio/") for a in attachments)


router_service = RouterService()
