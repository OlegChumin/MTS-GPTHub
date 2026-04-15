from collections import defaultdict

from backend.models.chat_models import ChatMessage


class MemoryService:
    def __init__(self, max_messages: int = 12):
        self.max_messages = max_messages
        self._history: dict[str, list[ChatMessage]] = defaultdict(list)

    def get_context(self, session_id: str) -> list[ChatMessage]:
        return list(self._history[session_id][-self.max_messages :])

    def has_context(self, session_id: str) -> bool:
        return bool(self._history[session_id])

    def append(self, session_id: str, role: str, content: str) -> None:
        self._history[session_id].append(ChatMessage(role=role, content=content))
        if len(self._history[session_id]) > self.max_messages:
            self._history[session_id] = self._history[session_id][-self.max_messages :]


memory_service = MemoryService()
