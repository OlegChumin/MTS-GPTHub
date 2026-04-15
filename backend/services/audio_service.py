from backend.models.chat_models import Attachment


class AudioService:
    async def transcribe(self, attachments: list[Attachment]) -> str:
        if not attachments:
            return ""
        names = ", ".join(attachment.filename for attachment in attachments)
        return (
            f"Аудиофайл(ы) получены: {names}. "
            "Для production-сценария здесь вызывается Whisper/ASR через MWS GPT; "
            "сейчас текстовая расшифровка недоступна, поэтому запрос передан в LLM как audio-context."
        )


audio_service = AudioService()
