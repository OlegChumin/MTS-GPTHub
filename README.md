# TraceDriven — GPTHub

Решение команды **TraceDriven** для трека  
**«GPTHub: единое окно для всех задач искусственного интеллекта»**

---

## 📌 Описание проекта

TraceDriven — это AI orchestration платформа, которая объединяет работу с:

- текстом (LLM)
- изображениями (VLM)
- аудио (ASR)
- файлами
- веб-ресурсами

в одном чат-интерфейсе.

Система автоматически определяет тип задачи и выбирает подходящую модель, сохраняя контекст взаимодействия.

---

## 🎯 Цель решения

- убрать необходимость переключаться между разными AI-сервисами
- обеспечить единый пользовательский сценарий
- реализовать автоматический выбор модели
- поддержать долгосрочную память и контекст

---

## 🚀 Быстрый запуск

### 1. Создать файл окружения

Скопируйте `.env.example` в `.env`

#### Windows PowerShell
```powershell
Copy-Item .env.example .env
```

#### Linux / macOS
```bash
cp .env.example .env
```

---

### 2. Заполнить переменные окружения

Откройте файл `.env` и укажите значения:

```env
MWS_GPT_API_KEY=your_api_key
MWS_GPT_BASE_URL=your_base_url
APP_ENV=local
APP_PORT=8080
```

---

### 3. Запуск проекта

```bash
docker compose up --build
```

После запуска поднимаются два сервиса:

- FastAPI Orchestrator — порт из `APP_PORT`, по умолчанию `8080`
- OpenWebUI — порт из `OPENWEBUI_PORT`, по умолчанию `3000`

Готовые страницы и эндпоинты:

- `http://localhost:3000/` — единый чат OpenWebUI
- `http://localhost:8080/` — проверка запуска Orchestrator
- `http://localhost:8080/health` — healthcheck Orchestrator
- `http://localhost:8080/docs` — Swagger UI со списком API-методов
- `http://localhost:8080/redoc` — альтернативная OpenAPI-документация
- `POST http://localhost:8080/chat` — основной orchestration endpoint
- `POST http://localhost:8080/chat/upload` — загрузка файла для анализа
- `GET http://localhost:8080/v1/models` — OpenAI-compatible список моделей для OpenWebUI
- `POST http://localhost:8080/v1/chat/completions` — OpenAI-compatible чат для OpenWebUI

Если в `.env` заданы другие `APP_PORT` или `OPENWEBUI_PORT`, замените порты
в URL на эти значения.

Пример запроса в Orchestrator:

```bash
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Запомни, что мой стек Python и FastAPI",
    "session_id": "demo",
    "selected_model": "auto",
    "attachments": [],
    "url": null,
    "input_type": "text"
  }'
```

Пример ответа:

```json
{
  "selected_mode": "llm",
  "selected_model": "mts-anya",
  "reason": "Выбран LLM-сценарий: специальных вложений или ссылок не найдено.",
  "memory_used": false,
  "response": "..."
}
```

Файл можно отправить через multipart:

```bash
curl -X POST http://localhost:8080/chat/upload \
  -F "session_id=demo" \
  -F "message=Кратко перескажи файл" \
  -F "input_type=file" \
  -F "file=@samples/example.txt"
```

---

### 4. Остановка проекта

```bash
docker compose down
```

---

## ⚙️ Переменные окружения

Файл `.env.example` содержит шаблон переменных:

- `MWS_GPT_API_KEY` — API ключ MWS GPT
- `MWS_GPT_BASE_URL` — базовый URL API
- `APP_ENV` — окружение (local/dev/prod)
- `APP_PORT` — порт приложения

---

## 🏗 Архитектура (в разработке)

Система строится как orchestration-слой:

```text
OpenWebUI -> FastAPI Orchestrator -> Router -> MWS GPT / File / Audio / Image / Web tools -> Memory
```

1. Принимает пользовательский запрос из OpenWebUI или `/chat`
2. Определяет тип задачи
3. Выбирает модель или инструмент автоматически либо использует ручной выбор
4. Добавляет память сессии и контекст вложений
5. Выполняет запрос через MWS GPT
6. Возвращает результат в единый чат

Подробное описание:

```
docs/architecture/README.md
```

---

## 📂 Структура проекта

```
backend/     - backend-логика и orchestration
frontend/    - UI / интеграция с OpenWebUI
infra/       - docker и конфигурация окружения
docs/        - архитектура, презентация, демо
scripts/     - вспомогательные скрипты
samples/     - тестовые данные для демонстрации
```

---

## 🧠 Планируемые возможности

- автоматический выбор модели
- ручной выбор модели
- мультимодальный ввод (текст, файлы, изображения, аудио)
- память пользователя и диалога
- работа с файлами
- анализ изображений
- интеграция с веб-ресурсами

---

## 👥 Команда

**TraceDriven**

Фокус команды:
- AI orchestration
- routing запросов
- мультимодальные сценарии
- production-ready архитектура

---

## 📌 Статус

Проект находится в активной разработке в рамках хакатона.
