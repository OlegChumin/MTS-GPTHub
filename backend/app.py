from fastapi import FastAPI

from backend.api.chat import router as chat_router


app = FastAPI(
    title="TraceDriven GPTHub Orchestrator",
    description="Unified chat orchestrator for OpenWebUI and direct API usage.",
    version="0.1.0",
)

app.include_router(chat_router)


@app.get("/")
def root():
    return {
        "status": "ok",
        "service": "TraceDriven GPTHub Orchestrator",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
