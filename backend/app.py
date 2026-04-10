from fastapi import FastAPI
from pydantic import BaseModel


app = FastAPI()


class ChatRequest(BaseModel):
    message: str


@app.get("/")
def root():
    return {"status": "ok"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/chat")
def chat(request: ChatRequest):
    return {
        "taskType": "text",
        "selectedMode": "llm",
        "reason": "Default text request",
        "response": f"Echo: {request.message}"
    }