from backend.models.chat_models import Attachment
from backend.services.mws_client import mws_client


class AudioService:
    async def transcribe(self, attachments: list[Attachment], model: str | None = None) -> str:
        if not attachments:
            return ""
        transcriptions = []
        for attachment in attachments:
            transcriptions.append(await mws_client.transcribe_audio(attachment, model=model))
        return "\n\n".join(transcriptions)


audio_service = AudioService()
