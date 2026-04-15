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
                content.append(
                    {
                        "type": "text",
                        "text": f"Файл изображения: {attachment.filename}, MIME: {media_type}.",
                    }
                )

        structured_response = await mws_client.chat_completion_raw(
            messages=[
                {
                    "role": "system",
                    "content": "Ты VLM-ассистент. Анализируй изображения и отвечай по-русски.",
                },
                {"role": "user", "content": content},
            ],
            model=model or mws_client.image_model,
        )
        if "multimodal-вызов недоступен" not in structured_response:
            return structured_response

        fallback_parts = [message or "Опиши и проанализируй изображение."]
        for attachment in attachments:
            if attachment.data_base64:
                media_type = attachment.content_type or "image/png"
                fallback_parts.append(
                    f"Изображение {attachment.filename}: data:{media_type};base64,{attachment.data_base64}"
                )
        fallback_response = await mws_client.chat_completion_raw(
            messages=[
                {
                    "role": "system",
                    "content": "Ты VLM-ассистент. Анализируй изображения по переданному data URI и отвечай по-русски.",
                },
                {"role": "user", "content": "\n\n".join(fallback_parts)},
            ],
            model=model or mws_client.image_model,
        )
        if "multimodal-вызов недоступен" in fallback_response:
            return structured_response
        return fallback_response


image_service = ImageService()
