import os
from typing import Any

import httpx

from backend.models.chat_models import ChatMessage, OpenAIModel, OpenAIModelsResponse


class MWSClient:
    def __init__(self):
        self.api_key = os.getenv("MWS_GPT_API_KEY", "")
        self.base_url = os.getenv("MWS_GPT_BASE_URL", "").rstrip("/")
        self.timeout = float(os.getenv("MWS_GPT_TIMEOUT", "60"))
        self.default_model = os.getenv("DEFAULT_MODEL", "mts-anya")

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

    async def list_models(self) -> OpenAIModelsResponse:
        fallback = OpenAIModelsResponse(
            data=[
                OpenAIModel(id="auto"),
                OpenAIModel(id=self.default_model),
                OpenAIModel(id="vlm"),
                OpenAIModel(id="whisper"),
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
