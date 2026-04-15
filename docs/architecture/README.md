# Архитектура TraceDriven GPTHub

TraceDriven GPTHub - единое AI-пространство для работы с текстом, файлами, ссылками, изображениями и аудио через привычный чатовый интерфейс. Решение построено вокруг OpenWebUI и собственного FastAPI Orchestrator, который принимает пользовательский запрос, определяет сценарий, добавляет контекст и вызывает MWS GPT.

## Цель решения

Основная цель архитектуры - убрать переключение между разными AI-сервисами и сохранить единый пользовательский поток:

- пользователь пишет в один чат;
- система сама определяет тип задачи;
- при необходимости пользователь вручную выбирает модель;
- история сессии используется как память диалога;
- файлы, ссылки, изображения и аудио проходят через общий orchestration layer;
- ответ возвращается в тот же чат.

## Контекстная схема

```text
Пользователь
    |
    v
OpenWebUI
    |
    | OpenAI-compatible API
    | /v1/models
    | /v1/chat/completions
    v
FastAPI Orchestrator
    |
    +--> Router Service
    |       |
    |       +--> LLM mode
    |       +--> File analysis mode
    |       +--> Web / search mode
    |       +--> Image analysis mode
    |       +--> Audio mode
    |
    +--> Memory Service
    +--> File Service
    +--> Web Service
    +--> Image Service
    +--> Audio Service
    |
    v
MWS GPT API
    |
    v
Ответ в единый чат
```

## Компоненты

| Компонент | Ответственность |
| --- | --- |
| OpenWebUI | Единый чатовый интерфейс, история диалога, ручной выбор модели через UI |
| FastAPI Orchestrator | Центральная точка входа для OpenWebUI и прямых API-запросов |
| Router Service | Автоматический выбор режима обработки запроса |
| Memory Service | Хранение последних сообщений по `session_id` |
| MWS Client | OpenAI-compatible клиент для вызовов MWS GPT |
| File Service | Извлечение текста из `txt`, `md`, `csv`, `json`, `log`, `pdf` |
| Web Service | Парсинг URL и интернет-поиск по текстовому запросу |
| Image Service | Выбор VLM-сценария для изображений |
| Audio Service | Выбор ASR-сценария для аудиофайлов |

## Backend структура

```text
backend/
  app.py
  api/
    chat.py
  models/
    chat_models.py
  services/
    audio_service.py
    chat_service.py
    file_service.py
    image_service.py
    memory_service.py
    mws_client.py
    router_service.py
    web_service.py
```

Разделение сделано так, чтобы endpoint-слой не содержал бизнес-логику:

- `api` принимает HTTP-запросы и вызывает сервисы;
- `models` описывает Pydantic-контракты;
- `services` содержит orchestration, routing, memory и интеграции.

## Основной поток запроса

1. Пользователь отправляет сообщение в OpenWebUI или напрямую в `/chat`.
2. Orchestrator нормализует входной контракт.
3. Router Service выбирает режим обработки.
4. Memory Service добавляет последние сообщения сессии.
5. Специализированный сервис готовит дополнительный контекст:
   - файл превращается в текст;
   - URL превращается в очищенный текст страницы;
   - search-запрос превращается в набор результатов поиска;
   - image/audio получают специализированный режим обработки.
6. MWS Client вызывает MWS GPT через `/v1/chat/completions`.
7. Ответ сохраняется в память сессии и возвращается в OpenWebUI.

## Автоматический выбор режима

Router Service использует явные и проверяемые правила:

| Условие | Режим | Модель по умолчанию |
| --- | --- | --- |
| Нет вложений, URL и search-интента | `llm` | `mts-anya` |
| Есть файл или `input_type=file` | `file_analysis` | `mts-anya` |
| Есть URL в поле `url` или тексте | `web` | `mts-anya` |
| Запрос начинается с `найди`, `поищи`, `search`, `find` или содержит `в интернете` | `web` | `mts-anya` |
| Есть изображение или `input_type=image` | `image_analysis` | `vlm` |
| Есть аудио или `input_type=audio` | `audio` | `whisper` |

Если пользователь передает `selected_model` со значением не `auto`, Orchestrator сохраняет ручной выбор и не заменяет модель автоматически.

## API контракты

### Основной orchestration endpoint

```http
POST /chat
```

```json
{
  "message": "string",
  "session_id": "string",
  "selected_model": "auto | mts-anya | ...",
  "attachments": [],
  "url": null,
  "input_type": "text | audio | image | file"
}
```

Ответ:

```json
{
  "selected_mode": "llm | file_analysis | image_analysis | web | audio",
  "selected_model": "mts-anya",
  "reason": "Почему выбран этот режим",
  "memory_used": true,
  "response": "Ответ модели"
}
```

### Загрузка файла

```http
POST /chat/upload
Content-Type: multipart/form-data
```

Поля:

- `message` - вопрос пользователя;
- `session_id` - идентификатор диалога;
- `selected_model` - ручной выбор модели или `auto`;
- `input_type` - обычно `file`, `audio` или `image`;
- `file` - загружаемый файл.

### OpenAI-compatible API для OpenWebUI

```http
GET /v1/models
POST /v1/chat/completions
```

Эти endpoint'ы позволяют OpenWebUI работать с Orchestrator как с OpenAI-compatible backend.

## Память

Memory Service хранит последние сообщения по `session_id` в памяти процесса. Перед вызовом MWS GPT Orchestrator формирует `messages` из:

- системного prompt;
- последних сообщений сессии;
- текущего пользовательского запроса;
- дополнительного контекста файла, страницы или поиска.

MVP-память закрывает сценарии:

- "запомни мой стек";
- "учитывай это дальше";
- "что я говорил ранее?";

Для production-версии хранилище можно заменить на Redis или PostgreSQL без изменения внешнего API.

## Поддерживаемые сценарии MVP

| Сценарий | Статус | Как работает |
| --- | --- | --- |
| Текстовый чат | Готово | OpenWebUI -> `/v1/chat/completions` -> MWS GPT |
| Ручной выбор модели | Готово | `selected_model != auto` сохраняется Orchestrator |
| Автоматический выбор модели | Готово | Router Service выбирает режим и модель |
| Память сессии | Готово | История хранится по `session_id` |
| File QA | Готово | `/chat/upload` и base64 attachments, извлечение текста |
| URL parsing | Готово | Загрузка страницы, очистка HTML, передача текста в MWS GPT |
| Интернет-поиск | Готово MVP | Search-интент превращается в результаты поиска |
| Image analysis | Готово при доступе к модели | Multimodal-вызов MWS GPT с VLM-моделью `qwen2.5-vl-32b-instruct-awq` |
| Audio / ASR | Готово при доступе к модели | Вызов MWS GPT `/v1/audio/transcriptions` с `whisper-turbo-local-preview` |
| Генерация изображений | Готово при доступе к модели | Вызов MWS GPT `/v1/images/generations` с `z-image-turbo` |

## Внешние зависимости

| Зависимость | Назначение |
| --- | --- |
| MWS GPT API | Основной AI-провайдер |
| OpenWebUI | Пользовательский чатовый интерфейс |
| Docker Compose | Однострочный запуск решения |
| FastAPI | Backend API и Swagger |
| httpx | HTTP-вызовы MWS GPT, страниц и поиска |
| BeautifulSoup | Очистка HTML и извлечение текста |
| pypdf | Извлечение текста из PDF |

## Запуск

```bash
docker compose up --build
```

После запуска доступны:

- `http://localhost:3000` - OpenWebUI;
- `http://localhost:8080/docs` - Swagger Orchestrator;
- `http://localhost:8080/health` - healthcheck.

## Ограничения MVP

- MWS GPT должен быть доступен по ключу из `.env`.
- VLM, ASR и text-to-image сценарии реализованы как реальные MWS GPT вызовы, но требуют подтвержденного доступа ключа к соответствующим моделям.
- Память хранится в памяти процесса и очищается при перезапуске контейнера.
- Интернет-поиск реализован как MVP через HTML-выдачу и подходит для демо, но в production лучше заменить на стабильный search API.
