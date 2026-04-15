import base64
import time
import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field


InputType = Literal["text", "audio", "image", "file"]
SelectedMode = Literal["llm", "file_analysis", "image_analysis", "image_generation", "web", "audio"]


class Attachment(BaseModel):
    filename: str
    content_type: str | None = None
    data_base64: str | None = None
    text: str | None = None

    @property
    def bytes_content(self) -> bytes:
        if not self.data_base64:
            return b""
        return base64.b64decode(self.data_base64)


class ChatRequest(BaseModel):
    message: str = ""
    session_id: str = "default"
    selected_model: str = "auto"
    attachments: list[Attachment] = Field(default_factory=list)
    url: str | None = None
    input_type: InputType = "text"

    @classmethod
    def from_upload(
        cls,
        message: str,
        session_id: str,
        selected_model: str,
        input_type: str,
        url: str | None,
        filename: str,
        content_type: str | None,
        content: bytes,
    ) -> "ChatRequest":
        return cls(
            message=message,
            session_id=session_id,
            selected_model=selected_model,
            input_type=input_type if input_type in {"text", "audio", "image", "file"} else "file",
            url=url,
            attachments=[
                Attachment(
                    filename=filename,
                    content_type=content_type,
                    data_base64=base64.b64encode(content).decode("ascii"),
                )
            ],
        )


class ChatResponse(BaseModel):
    selected_mode: SelectedMode
    selected_model: str
    reason: str
    memory_used: bool
    response: str
    artifacts: list[dict[str, str]] = Field(default_factory=list)


class RouteDecision(BaseModel):
    selected_mode: SelectedMode
    selected_model: str
    reason: str


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class OpenAIModel(BaseModel):
    id: str
    object: str = "model"
    created: int = Field(default_factory=lambda: int(time.time()))
    owned_by: str = "tracedriven"


class OpenAIModelsResponse(BaseModel):
    object: str = "list"
    data: list[OpenAIModel]


class OpenAIChatMessage(BaseModel):
    role: str
    content: Any

    def as_text(self) -> str:
        if isinstance(self.content, str):
            return self.content
        if isinstance(self.content, list):
            parts: list[str] = []
            for item in self.content:
                if isinstance(item, dict):
                    if item.get("type") == "text":
                        parts.append(str(item.get("text", "")))
                    elif item.get("type") == "image_url":
                        parts.append("[image_url attachment]")
                else:
                    parts.append(str(item))
            return "\n".join(part for part in parts if part)
        return str(self.content)


class OpenAIChatCompletionRequest(BaseModel):
    model: str = "auto"
    messages: list[OpenAIChatMessage]
    stream: bool = False
    temperature: float | None = None
    max_tokens: int | None = None
    session_id: str | None = None


class OpenAIChoice(BaseModel):
    index: int = 0
    message: dict[str, str]
    finish_reason: str = "stop"


class OpenAIChatCompletionResponse(BaseModel):
    id: str = Field(default_factory=lambda: f"chatcmpl-{uuid.uuid4().hex}")
    object: str = "chat.completion"
    created: int = Field(default_factory=lambda: int(time.time()))
    model: str
    choices: list[OpenAIChoice]
