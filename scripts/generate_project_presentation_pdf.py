from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Flowable,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "docs" / "TraceDriven_GPT_Hub_Presentation.pdf"
FONT_REGULAR = Path("C:/Windows/Fonts/arial.ttf")
FONT_BOLD = Path("C:/Windows/Fonts/arialbd.ttf")

RED = colors.HexColor("#D5001F")
BLACK = colors.HexColor("#1B1F24")
GRAY = colors.HexColor("#5A5F66")
LIGHT_GRAY = colors.HexColor("#F3F4F6")
GREEN = colors.HexColor("#148A42")
BLUE = colors.HexColor("#0B6E99")


class Rule(Flowable):
    def __init__(self, width: float, color=RED, thickness: float = 2):
        super().__init__()
        self.width = width
        self.color = color
        self.thickness = thickness
        self.height = thickness + 2

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thickness)
        self.canv.line(0, 0, self.width, 0)


def register_fonts() -> tuple[str, str]:
    if FONT_REGULAR.exists() and FONT_BOLD.exists():
        pdfmetrics.registerFont(TTFont("DeckFont", str(FONT_REGULAR)))
        pdfmetrics.registerFont(TTFont("DeckFont-Bold", str(FONT_BOLD)))
        return "DeckFont", "DeckFont-Bold"
    return "Helvetica", "Helvetica-Bold"


REGULAR, BOLD = register_fonts()


def styles():
    return {
        "kicker": ParagraphStyle(
            "kicker",
            fontName=BOLD,
            fontSize=10,
            leading=12,
            textColor=RED,
            alignment=TA_LEFT,
            spaceAfter=3 * mm,
        ),
        "title": ParagraphStyle(
            "title",
            fontName=BOLD,
            fontSize=28,
            leading=32,
            textColor=BLACK,
            alignment=TA_LEFT,
            spaceAfter=3 * mm,
        ),
        "subtitle": ParagraphStyle(
            "subtitle",
            fontName=REGULAR,
            fontSize=13,
            leading=18,
            textColor=GRAY,
            alignment=TA_LEFT,
            spaceAfter=6 * mm,
        ),
        "section": ParagraphStyle(
            "section",
            fontName=BOLD,
            fontSize=22,
            leading=27,
            textColor=BLACK,
            spaceAfter=3 * mm,
        ),
        "body": ParagraphStyle(
            "body",
            fontName=REGULAR,
            fontSize=11,
            leading=15,
            textColor=BLACK,
            spaceAfter=2 * mm,
        ),
        "small": ParagraphStyle(
            "small",
            fontName=REGULAR,
            fontSize=9,
            leading=12,
            textColor=GRAY,
        ),
        "metric": ParagraphStyle(
            "metric",
            fontName=BOLD,
            fontSize=17,
            leading=20,
            textColor=RED,
            alignment=TA_CENTER,
        ),
        "metric_label": ParagraphStyle(
            "metric_label",
            fontName=REGULAR,
            fontSize=9,
            leading=12,
            textColor=BLACK,
            alignment=TA_CENTER,
        ),
        "table": ParagraphStyle(
            "table",
            fontName=REGULAR,
            fontSize=8.5,
            leading=10.5,
            textColor=BLACK,
        ),
        "table_head": ParagraphStyle(
            "table_head",
            fontName=BOLD,
            fontSize=8.5,
            leading=10.5,
            textColor=colors.white,
        ),
    }


S = styles()


def p(text: str, style: str = "body") -> Paragraph:
    return Paragraph(text, S[style])


def bullets(items: list[str]) -> ListFlowable:
    return ListFlowable(
        [ListItem(p(item), leftIndent=8) for item in items],
        bulletType="bullet",
        start="circle",
        leftIndent=12,
        bulletFontName=REGULAR,
        bulletFontSize=8,
    )


def table(data: list[list[str]], widths: list[float] | None = None) -> Table:
    rows = []
    for row_index, row in enumerate(data):
        style = S["table_head"] if row_index == 0 else S["table"]
        rows.append([Paragraph(cell, style) for cell in row])
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), RED),
                ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D9DDE3")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return t


def metrics(items: list[tuple[str, str]]) -> Table:
    row = []
    for value, label in items:
        row.append(Paragraph(f"<b>{value}</b><br/>{label}", S["metric_label"]))
    t = Table([row], colWidths=[55 * mm] * len(items), rowHeights=[22 * mm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_GRAY),
                ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9DDE3")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9DDE3")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return t


def slide(story: list, title: str, content: list, kicker: str = "TraceDriven GPTHub"):
    story.append(p(kicker, "kicker"))
    story.append(p(title, "section"))
    story.append(Rule(250 * mm))
    story.append(Spacer(1, 5 * mm))
    story.extend(content)
    story.append(PageBreak())


def title_slide(story: list):
    story.append(Spacer(1, 22 * mm))
    story.append(p("True Tech Hack 2026 | GPTHub", "kicker"))
    story.append(p("TraceDriven GPTHub", "title"))
    story.append(
        p(
            "Единый AI-чат с автоматическим выбором модели, памятью, файлами, web/search, VLM, ASR и генерацией изображений",
            "subtitle",
        )
    )
    story.append(Rule(250 * mm))
    story.append(Spacer(1, 12 * mm))
    story.append(
        metrics(
            [
                ("1 окно", "для всех AI-сценариев"),
                ("12/12", "обязательных фич закрыто"),
                ("MWS GPT", "единый AI-провайдер"),
            ]
        )
    )
    story.append(Spacer(1, 22 * mm))
    story.append(p("Команда TraceDriven", "small"))
    story.append(PageBreak())


def build_story() -> list:
    story: list = []
    title_slide(story)

    slide(
        story,
        "Проблема",
        [
            bullets(
                [
                    "Сотрудники переключаются между разными AI-сервисами для текста, файлов, изображений, аудио и поиска.",
                    "Контекст теряется между инструментами, из-за этого падает скорость и доверие к AI.",
                    "Ручной выбор подходящей модели требует технической экспертизы от обычного пользователя.",
                    "Бизнесу нужен единый интерфейс, где AI сам выбирает инструмент и помнит ход работы.",
                ]
            ),
            Spacer(1, 6 * mm),
            metrics(
                [
                    ("разные UI", "для типовых AI-задач"),
                    ("потеря контекста", "между запросами и сервисами"),
                    ("ручной выбор", "модели вместо автоматизации"),
                ]
            ),
        ],
    )

    slide(
        story,
        "Решение",
        [
            p(
                "TraceDriven GPTHub объединяет OpenWebUI и FastAPI Orchestrator. Пользователь работает в привычном чате, а backend определяет тип задачи, добавляет память и вызывает нужный сценарий через MWS GPT.",
            ),
            bullets(
                [
                    "Единый чатовый UX на базе OpenWebUI.",
                    "Автоматический routing: текст, файл, URL/search, изображение, аудио, генерация изображения.",
                    "Ручной выбор модели сохраняется, если пользователь хочет управлять поведением.",
                    "Память по session_id поддерживает последовательный диалог.",
                    "Docker Compose поднимает весь контур одной командой.",
                ]
            ),
        ],
    )

    slide(
        story,
        "Архитектура",
        [
            table(
                [
                    ["Слой", "Назначение"],
                    ["OpenWebUI", "Единый чатовый интерфейс и ручной выбор модели"],
                    ["FastAPI Orchestrator", "Единая точка входа /chat, /chat/upload и OpenAI-compatible /v1"],
                    ["Router Service", "Выбор режима: llm, file_analysis, web, image_analysis, audio, image_generation"],
                    ["Memory Service", "Последние сообщения сессии подмешиваются в prompt"],
                    ["MWS GPT Client", "Вызовы chat completions, audio transcriptions, image generations"],
                    ["Tool Services", "File, Web/Search, Image, Audio preprocessing"],
                ],
                [45 * mm, 205 * mm],
            ),
            Spacer(1, 6 * mm),
            p("Схема потока: OpenWebUI -> FastAPI Orchestrator -> Router -> Services -> MWS GPT -> ответ в чат."),
        ],
    )

    slide(
        story,
        "Автоматизация маршрутизации",
        [
            table(
                [
                    ["Условие", "Режим", "Модель"],
                    ["Обычный текст", "llm", "mws-gpt-alpha"],
                    ["Файл или input_type=file", "file_analysis", "mws-gpt-alpha"],
                    ["URL или search-интент", "web", "mws-gpt-alpha"],
                    ["Изображение", "image_analysis", "qwen2.5-vl"],
                    ["Аудио", "audio", "whisper-turbo-local + mws-gpt-alpha"],
                    ["Просьба нарисовать", "image_generation", "qwen-image"],
                ],
                [83 * mm, 75 * mm, 92 * mm],
            ),
            Spacer(1, 5 * mm),
            p("Если выбран `selected_model != auto`, ручной выбор пользователя имеет приоритет."),
        ],
    )

    slide(
        story,
        "Функциональность",
        [
            table(
                [
                    ["Сценарий", "Статус", "Как работает"],
                    ["Текстовый чат", "Готово", "OpenWebUI -> /v1/chat/completions -> MWS GPT"],
                    ["Файлы", "Готово", "txt, md, csv, json, log, pdf -> текст в контекст"],
                    ["Web/search", "Готово", "URL parsing и internet search как отдельный tool flow"],
                    ["Изображения", "Готово", "VLM qwen2.5-vl"],
                    ["Аудио/голос", "Готово", "Whisper ASR + LLM-анализ расшифровки"],
                    ["Генерация картинок", "Готово", "qwen-image возвращает URL изображения"],
                ],
                [50 * mm, 35 * mm, 165 * mm],
            )
        ],
    )

    slide(
        story,
        "Память и контекст",
        [
            bullets(
                [
                    "История хранится по `session_id` и добавляется в `messages` перед вызовом MWS GPT.",
                    "Память не формальная: модель реально учитывает факты из предыдущих сообщений.",
                    "Файлы, web-страницы, результаты поиска и расшифровки аудио добавляются как дополнительный контекст.",
                    "Production-расширение: заменить in-memory storage на Redis/PostgreSQL без изменения внешнего API.",
                ]
            ),
            Spacer(1, 5 * mm),
            table(
                [
                    ["Демо", "Ожидаемое поведение"],
                    ["Пользователь: Запомни мой стек Python и FastAPI", "Факт сохраняется в памяти сессии"],
                    ["Пользователь: Какой мой стек?", "Ответ строится с учетом предыдущего сообщения"],
                ],
                [90 * mm, 160 * mm],
            ),
        ],
    )

    slide(
        story,
        "UX и пользовательский сценарий",
        [
            bullets(
                [
                    "Пользователь остается в одном чате и не думает о выборе сервиса.",
                    "OpenWebUI сохраняет привычную механику: чат, история, selector модели.",
                    "Swagger остается для технического демо и проверки `selected_mode`, `selected_model`, `reason`.",
                    "Ответы возвращаются в Markdown: списки, таблицы, кодовые блоки и ссылки на generated images.",
                    "Запуск решения: `docker compose up --build`.",
                ]
            )
        ],
    )

    slide(
        story,
        "Демо-сценарий",
        [
            table(
                [
                    ["Шаг", "Что показываем", "Критерий"],
                    ["1", "Запуск Docker Compose и OpenWebUI", "Целостный продуктовый UX"],
                    ["2", "Текстовый диалог + Markdown/code", "Базовый чат"],
                    ["3", "Память между сообщениями", "Качество контекста"],
                    ["4", "Файл example.txt", "File QA"],
                    ["5", "Search и URL parsing", "Web tools"],
                    ["6", "Image, audio, image generation", "Мультимодальность"],
                    ["7", "Ручной selected_model", "Контроль пользователя"],
                ],
                [20 * mm, 150 * mm, 80 * mm],
            )
        ],
    )

    slide(
        story,
        "Техническая готовность",
        [
            metrics(
                [
                    ("Docker", "one-command запуск"),
                    ("Swagger", "контракты API"),
                    ("OpenAI-compatible", "интеграция OpenWebUI"),
                ]
            ),
            Spacer(1, 7 * mm),
            bullets(
                [
                    "Backend build проходит, контейнеры backend и OpenWebUI поднимаются.",
                    "MWS GPT ключ проверен: `/v1/models`, текст, память, file QA, search, VLM, ASR и image generation работают.",
                    "Заполнены README, architecture PDF, feature template XLSX.",
                    "Подготовлены sample-файлы для демонстрации.",
                ]
            ),
        ],
    )

    slide(
        story,
        "Продуктовая ценность",
        [
            bullets(
                [
                    "Сокращение времени на типовые AI-задачи за счет единого интерфейса.",
                    "Меньше ошибок выбора модели: routing делает это автоматически.",
                    "Выше доверие к AI: пользователь видит последовательный диалог и может вручную выбрать модель.",
                    "Быстрое внедрение: OpenWebUI как готовый UX, FastAPI как расширяемый orchestration layer.",
                    "Масштабируемость: можно добавлять новые tools без переписывания пользовательского интерфейса.",
                ]
            ),
        ],
    )

    slide(
        story,
        "Что дальше",
        [
            table(
                [
                    ["Направление", "Что улучшаем"],
                    ["Persistent memory", "Redis/PostgreSQL, профили пользователя и долговременные факты"],
                    ["UI-индикаторы", "Явное отображение выбранного режима, модели и причины routing"],
                    ["Search API", "Заменить HTML search на стабильный production search provider"],
                    ["Deep Research", "Многошаговый поиск, источники, citations и финальный отчет"],
                    ["Презентации", "Генерация структуры слайдов и экспорт PPTX/PDF"],
                ],
                [60 * mm, 190 * mm],
            ),
        ],
    )

    slide(
        story,
        "Итог",
        [
            p(
                "TraceDriven GPTHub уже работает как единый AI-продукт: OpenWebUI, Orchestrator, MWS GPT, память, автоматический и ручной выбор модели, файлы, web/search, изображения, аудио и генерация изображений.",
            ),
            Spacer(1, 6 * mm),
            metrics(
                [
                    ("полнота", "обязательные сценарии закрыты"),
                    ("автоматизация", "понятные правила routing"),
                    ("UX", "единый чат вместо набора экранов"),
                ]
            ),
        ],
    )

    if story and isinstance(story[-1], PageBreak):
        story.pop()
    return story


def add_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(REGULAR, 8)
    canvas.setFillColor(GRAY)
    canvas.drawString(15 * mm, 9 * mm, "TraceDriven GPTHub")
    canvas.drawRightString(282 * mm, 9 * mm, f"{doc.page}")
    canvas.restoreState()


def main() -> None:
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(TARGET),
        pagesize=landscape(A4),
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=13 * mm,
        bottomMargin=14 * mm,
        title="TraceDriven GPTHub Presentation",
        author="TraceDriven",
    )
    doc.build(build_story(), onFirstPage=add_footer, onLaterPages=add_footer)
    print(TARGET)


if __name__ == "__main__":
    main()
