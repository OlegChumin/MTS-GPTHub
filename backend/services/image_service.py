from backend.models.chat_models import Attachment


class ImageService:
    async def describe(self, attachments: list[Attachment]) -> str:
        if not attachments:
            return ""
        names = ", ".join(attachment.filename for attachment in attachments)
        return (
            f"Изображение(я) получены: {names}. "
            "Для production-сценария здесь вызывается VLM через MWS GPT; "
            "сейчас в контекст добавлены метаданные изображения."
        )


image_service = ImageService()
