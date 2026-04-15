# Матрица фич GPTHub

| Фича | Статус | Реализация | Как показать |
| --- | --- | --- | --- |
| Единый чат | Готово MVP | OpenWebUI подключен к FastAPI Orchestrator через `/v1/chat/completions` | `docker compose up --build`, открыть `http://localhost:3000` |
| Автоматический выбор режима | Готово MVP | `backend/services/router_service.py` | Отправить текст, файл, URL, image/audio attachment в `/chat` |
| Ручной выбор модели | Готово MVP | `selected_model != auto` сохраняется и передается в MWS | Запрос в `/chat` с `selected_model=mts-anya` |
| Память сессии | Готово MVP | In-memory history по `session_id` | Сказать "мой стек Python", затем спросить "какой мой стек?" |
| MWS GPT integration | Готово MVP | OpenAI-like client `/v1/chat/completions`, ключ из `.env` | Заполнить `MWS_GPT_API_KEY` и `MWS_GPT_BASE_URL`, отправить запрос |
| File QA | Готово MVP | `/chat/upload`, base64 attachments, txt/md/pdf extraction | Загрузить txt/pdf и задать вопрос по файлу |
| Поиск в интернете | Готово MVP | `web_service.py` выполняет DuckDuckGo HTML search для запросов вида "найди/поищи/search ..." | Отправить "найди MWS GPT в интернете" |
| URL/web parsing | Готово MVP | `web_service.py` скачивает страницу и чистит HTML | Передать `url` или ссылку в тексте |
| Audio flow | Готово при доступе к модели | Авто-роутинг в `audio`, вызов MWS `/v1/audio/transcriptions` с `whisper-turbo-local` | Загрузить audio attachment через `/chat/upload` |
| Image flow | Готово при доступе к модели | Авто-роутинг в `image_analysis`, multimodal-вызов MWS `/v1/chat/completions` с `qwen2.5-vl` | Загрузить image attachment через `/chat/upload` |
| Генерация изображений | Готово при доступе к модели | Запросы "нарисуй/создай изображение/сгенерируй картинку" вызывают MWS `/v1/images/generations` с `qwen-image` | Отправить "нарисуй красный футуристичный офис" |
| Swagger/API docs | Готово | FastAPI `/docs` | Открыть `http://localhost:8080/docs` |
