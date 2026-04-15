from backend.models.chat_models import Attachment


class FileService:
    def extract_text(self, attachments: list[Attachment]) -> str:
        chunks: list[str] = []
        for attachment in attachments:
            text = attachment.text or self._decode_attachment(attachment)
            if text:
                chunks.append(f"Файл {attachment.filename}:\n{text}")
        return "\n\n".join(chunks)

    def _decode_attachment(self, attachment: Attachment) -> str:
        filename = attachment.filename.lower()
        content_type = (attachment.content_type or "").lower()
        data = attachment.bytes_content

        if not data:
            return ""

        if filename.endswith((".txt", ".md", ".csv", ".json", ".log")) or content_type.startswith("text/"):
            return data.decode("utf-8", errors="replace")

        if filename.endswith(".pdf") or content_type == "application/pdf":
            return self._extract_pdf(data)

        return (
            f"[{attachment.filename}] Загруженный файл получен, но извлечение текста для этого формата "
            "пока не поддерживается. Для демо используйте txt, md или pdf."
        )

    def _extract_pdf(self, data: bytes) -> str:
        try:
            from pypdf import PdfReader
        except ImportError:
            return "PDF получен, но зависимость pypdf не установлена."

        try:
            import io

            reader = PdfReader(io.BytesIO(data))
            return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
        except Exception as exc:
            return f"Не удалось извлечь текст из PDF: {exc}"


file_service = FileService()
