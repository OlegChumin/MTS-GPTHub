from fastapi import APIRouter, File, Form, UploadFile

from backend.models.chat_models import (
    ChatRequest,
    ChatResponse,
    OpenAIChatCompletionRequest,
    OpenAIModelsResponse,
)
from backend.services.chat_service import chat_service
from backend.services.mws_client import mws_client


router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    return await chat_service.handle_chat(request)


@router.post("/chat/upload", response_model=ChatResponse)
async def chat_upload(
    message: str = Form(""),
    session_id: str = Form("default"),
    selected_model: str = Form("auto"),
    input_type: str = Form("file"),
    url: str | None = Form(None),
    file: UploadFile = File(...),
) -> ChatResponse:
    content = await file.read()
    request = ChatRequest.from_upload(
        message=message,
        session_id=session_id,
        selected_model=selected_model,
        input_type=input_type,
        url=url,
        filename=file.filename or "upload",
        content_type=file.content_type,
        content=content,
    )
    return await chat_service.handle_chat(request)


@router.get("/v1/models", response_model=OpenAIModelsResponse)
async def openai_models() -> OpenAIModelsResponse:
    return await mws_client.list_models()


@router.post("/v1/chat/completions")
async def openai_chat_completions(request: OpenAIChatCompletionRequest):
    return await chat_service.handle_openai_chat_completion(request)
