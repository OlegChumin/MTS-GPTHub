from backend.models.chat_models import Attachment
from backend.services.mws_client import mws_client


class ImageService:
    async def describe(self, message: str, attachments: list[Attachment], model: str | None = None) -> str:
        if not attachments:
            return ""
        content: list[dict] = [{"type": "text", "text": message or "Опиши и проанализируй изображение."}]
        for attachment in attachments:
            media_type = attachment.content_type or "image/png"
            if attachment.data_base64:
                content.append(
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{media_type};base64,{attachment.data_base64}",
                        },
                    }
                )

        return await mws_client.chat_completion_raw(
            messages=[
                {
                    "role": "system",
                    "content": "Ты VLM-ассистент. Анализируй изображения и отвечай по-русски.",
                },
                {"role": "user", "content": content},
            ],
            model=model or mws_client.image_model,
        )


image_service = ImageService()
