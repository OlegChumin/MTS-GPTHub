# Архитектура TraceDriven GPTHub

## Целевая схема

```text
OpenWebUI
  -> FastAPI Orchestrator
    -> Router Service
      -> MWS GPT chat/completions
      -> File Service
      -> Audio Service
      -> Image Service
      -> Web Service
    -> Memory Service
```

## Основной сценарий

Пользователь работает в едином чате OpenWebUI. OpenWebUI отправляет сообщения в FastAPI Orchestrator через OpenAI-compatible API `/v1/chat/completions`. Для прямого демо и интеграций также доступен endpoint `/chat` с расширенным контрактом: `message`, `session_id`, `selected_model`, `attachments`, `url`, `input_type`.

Orchestrator определяет сценарий, подмешивает контекст сессии и дополнительные данные, вызывает MWS GPT через `/v1/chat/completions`, сохраняет ход диалога в памяти и возвращает ответ в чат.

## Автоматический выбор режима

Router Service использует прозрачные правила:

- есть изображение или `input_type=image` -> `image_analysis`
- есть аудио или `input_type=audio` -> `audio`
- есть файл или `input_type=file` -> `file_analysis`
- есть URL в поле `url` или тексте сообщения -> `web`
- иначе -> `llm`

Если пользователь выбрал конкретную модель вручную, Orchestrator сохраняет этот выбор. Если выбрано `auto`, модель назначается по режиму: `mts-anya` для текста, файлов и web, `vlm` для изображений, `whisper` для аудио.

## Память

Memory Service хранит последние сообщения по `session_id` в памяти процесса. Перед вызовом MWS GPT в `messages` добавляется системный prompt и последние сообщения сессии. Это закрывает MVP-сценарии:

- пользователь сообщает постоянный факт;
- задает следующий вопрос без повторения факта;
- Orchestrator передает историю модели.

Для production-версии хранилище можно заменить на Redis/PostgreSQL без изменения API-контракта.

## Поддерживаемые сценарии MVP

- текстовый диалог через OpenWebUI и `/chat`;
- ручной выбор модели через поле `selected_model` или selector OpenWebUI;
- анализ `txt`, `md`, `csv`, `json`, `log`, `pdf` через `/chat/upload` или base64 attachments;
- URL flow: загрузка страницы, очистка HTML и передача текста в MWS GPT;
- image flow: авто-выбор VLM-сценария и передача метаданных изображения;
- audio flow: авто-выбор ASR-сценария и fallback-контекст, если Whisper/MWS ASR недоступен;
- OpenAI-compatible `/v1/models` и `/v1/chat/completions` для подключения OpenWebUI.

## Внешние зависимости

- MWS GPT API: основной LLM/VLM/ASR провайдер;
- OpenWebUI: единый чатовый интерфейс;
- FastAPI: backend orchestration API;
- httpx: вызовы MWS GPT и загрузка страниц;
- pypdf: извлечение текста из PDF;
- BeautifulSoup: извлечение текста из HTML.
