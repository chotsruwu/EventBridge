# -*- coding: utf-8 -*-
"""
Сборка ТД «Программа База данных» в .docx по параметрам оформления (методичка):
Times New Roman 14; без жирного/курсива/подчёркивания; по ширине; красная строка 1,5 см;
одинарный межстрочный; 0 pt до/после абзаца; разрыв страницы перед разделами 1–14;
два пустых абзаца после заголовка раздела; один пустой перед подразделом, два после;
рисунки и таблицы — подписи и ссылки в тексте; маркер — длинное тире (–).
"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

RED = Cm(1.5)
DASH = "\u2013"  # длинное тире


def _clear_run_format(run) -> None:
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    run.bold = False
    run.italic = False
    run.underline = False


def _set_table_full_width(table) -> None:
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    if tbl_pr is None:
        tbl_pr = OxmlElement("w:tblPr")
        tbl.insert(0, tbl_pr)
    tbl_w = OxmlElement("w:tblW")
    tbl_w.set(qn("w:w"), "5000")
    tbl_w.set(qn("w:type"), "pct")
    tbl_pr.append(tbl_w)


def _set_page_and_normal(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(14)
    normal.font.bold = False
    normal.font.italic = False
    pf = normal.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.line_spacing = 1.0
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(3)
        section.right_margin = Cm(1.5)


def _para(
    doc: Document,
    text: str,
    *,
    align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    first_indent: bool = True,
    font_name: str = "Times New Roman",
    font_size: Pt | None = None,
) -> None:
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.line_spacing = 1.0
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    if first_indent and align == WD_ALIGN_PARAGRAPH.JUSTIFY:
        pf.first_line_indent = RED
    else:
        pf.first_line_indent = None
    r = p.add_run(text)
    r.font.name = font_name
    r.font.size = font_size or Pt(14)
    _clear_run_format(r)


def _empty(doc: Document, n: int = 1) -> None:
    for _ in range(n):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
        pf.line_spacing = 1.0
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)


def _center_heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.line_spacing = 1.0
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = None
    r = p.add_run(text)
    _clear_run_format(r)


def _section_title(doc: Document, text: str, *, page_break: bool) -> None:
    if page_break:
        doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.first_line_indent = RED
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.line_spacing = 1.0
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    r = p.add_run(text)
    _clear_run_format(r)
    _empty(doc, 2)


def _subsection_title(doc: Document, text: str) -> None:
    _empty(doc, 1)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.first_line_indent = RED
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.line_spacing = 1.0
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    r = p.add_run(text)
    _clear_run_format(r)
    _empty(doc, 2)


def _bullet(doc: Document, text: str) -> None:
    _para(doc, f"{DASH} {text}")


def _table_caption(doc: Document, caption: str) -> None:
    _para(doc, caption, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_indent=True)


def _figure_caption_centered(doc: Document, caption: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.line_spacing = 1.0
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = None
    r = p.add_run(caption)
    _clear_run_format(r)


def _figure_lines_centered(doc: Document, lines: list[str]) -> None:
    for line in lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
        pf.line_spacing = 1.0
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.first_line_indent = None
        r = p.add_run(line)
        _clear_run_format(r)


def _table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_full_width(t)
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        cp = hdr[i].paragraphs[0]
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_before = Pt(0)
        cp.paragraph_format.space_after = Pt(0)
        rr = cp.add_run(h)
        _clear_run_format(rr)
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            cell = t.rows[ri].cells[ci]
            cell.text = ""
            cp = cell.paragraphs[0]
            cp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            cp.paragraph_format.first_line_indent = None
            cp.paragraph_format.space_before = Pt(0)
            cp.paragraph_format.space_after = Pt(0)
            rr = cp.add_run(val)
            _clear_run_format(rr)
    _empty(doc, 1)


def build(out_path: Path) -> None:
    doc = Document()
    _set_page_and_normal(doc)

    # Титульный блок (по центру, без красной строки)
    p0 = doc.add_paragraph()
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(0)
    r0 = p0.add_run("ТЕХНИЧЕСКАЯ ДОКУМЕНТАЦИЯ")
    _clear_run_format(r0)

    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.space_before = Pt(0)
    p1.paragraph_format.space_after = Pt(0)
    r1 = p1.add_run("Программа «База данных»")
    _clear_run_format(r1)

    _empty(doc, 1)
    _para(doc, "Вид документа: описание программы (техническая документация).")
    _para(doc, "Обозначение документа: _________________________ (заполняет заказчик или НИОКР).")
    _empty(doc, 1)

    _para(doc, "Титульный лист (поля для заполнения).")
    _empty(doc, 2)
    _table(
        doc,
        ["Поле", "Значение"],
        [
            ["Организация", "(полное наименование образовательной организации)"],
            ["Кафедра", "(наименование)"],
            ["Документ", "ТЕХНИЧЕСКАЯ ДОКУМЕНТАЦИЯ"],
            ["Тема", "Программа «База данных»"],
            ["Исполнитель", "(ФИО, группа)"],
            ["Руководитель", "(ФИО, должность)"],
            ["Город, год", "(например, Москва — 2026)"],
        ],
    )

    _center_heading(doc, "Реферат")
    _empty(doc, 2)
    _para(doc, "Документ содержит ___ л., ___ рис., ___ табл., ___ ист.")
    _para(
        doc,
        "Программа «База данных» (Dictionary_app); Python; PyQt5; SQLite; PostgreSQL; импорт Excel.",
    )

    _center_heading(doc, "Содержание")
    _empty(doc, 2)
    toc = [
        "1. Общие сведения",
        "2. Архитектура приложения",
        "3. Структура проекта",
        "4. Точка входа",
        "5. Графический интерфейс (модуль src/gui.py)",
        "6. Слой доступа к данным (модуль src/database.py)",
        "7. Сценарий импорта из Excel",
        "8. Модуль автоматического перевода (модуль src/translator.py)",
        "9. Структура базы данных",
        "10. Установка и развёртывание",
        "11. Конфигурация через переменные окружения",
        "12. Зависимости",
        "13. Безопасность и ограничения",
        "14. Журналирование",
    ]
    for line in toc:
        _para(doc, line)

    # Разделы 1–14 с новой страницы
    _section_title(doc, "1. Общие сведения", page_break=True)
    _para(
        doc,
        "Наименование программы: «База данных» (Dictionary_app). Назначение: ведение справочника "
        "технических аббревиатур (аббревиатура — английская расшифровка — русская расшифровка) "
        "с возможностью поиска, ручного редактирования и массового импорта данных из файлов Excel. "
        "Тип программы: настольное приложение с графическим интерфейсом. Платформа: Windows 10 / 11 (x64). "
        "Язык реализации: Python 3.10+. Графическая библиотека: PyQt5. СУБД: SQLite (по умолчанию) "
        "или PostgreSQL 14+ (опционально). Архитектурный стиль: трёхслойная архитектура "
        "«GUI — слой доступа к данным — БД».",
    )

    _section_title(doc, "2. Архитектура приложения", page_break=True)
    _para(
        doc,
        "Приложение построено по принципу разделения ответственности и состоит из трёх логических слоёв:",
    )
    _para(
        doc,
        "1. слой представления (UI) — модуль src/gui.py. Реализует главное окно, диалоги, "
        "оверлеи загрузки и обработку действий пользователя;",
    )
    _para(
        doc,
        "2. слой доступа к данным (DAL) — модуль src/database.py. Содержит класс DatabaseManager, "
        "инкапсулирующий все SQL-запросы. Работает прозрачно как с SQLite, так и с PostgreSQL; "
        "выбор бэкенда определяется наличием переменной окружения DATABASE_URL / POSTGRES_DSN;",
    )
    _para(
        doc,
        "3. слой хранения данных — файл базы SQLite database/dictionary.db либо удалённый сервер PostgreSQL.",
    )
    _para(doc, "Дополнительно предусмотрены:")
    _bullet(doc, "модуль автоматического перевода src/translator.py (вспомогательный, использует deep_translator и Google Translate);")
    _bullet(doc, "утилитарные скрипты в корне проекта (импорт Excel, диагностика, создание пустой базы).")
    _para(
        doc,
        "Схема взаимодействия компонентов приведена на рисунке 1.",
    )
    _empty(doc, 1)
    _figure_lines_centered(
        doc,
        [
            "[Пользователь]",
            "     │",
            "     ▼",
            "[GUI: PyQt5 — DictionaryWindow]",
            "     │",
            "     ▼",
            "[DatabaseManager (sqlite3 / psycopg2)]",
            "     │",
            "     ▼",
            "[SQLite-файл dictionary.db]   или   [PostgreSQL-сервер]",
        ],
    )
    _empty(doc, 1)
    _figure_caption_centered(doc, f"Рисунок 1 {DASH} Схема взаимодействия компонентов")
    _empty(doc, 1)

    _section_title(doc, "3. Структура проекта", page_break=True)
    tree = """Dictionary_app/
├── main.py                     # Точка входа без сплеш-экрана
├── Словарь.spec / dictionary.spec   # Конфиги PyInstaller для сборки .exe
├── docker-compose.yml          # Поднятие PostgreSQL в контейнере
├── .env.example                # Пример строки подключения к PostgreSQL
├── create_empty_db.py          # Создание пустой БД SQLite
├── import_excel.py             # CLI-импорт Excel в БД
├── diagnose_excel.py           # Диагностика структуры Excel-файла
├── debug_diagnostic.py         # Отладочные проверки
├── src/
│   ├── gui.py                  # Графический интерфейс (PyQt5)
│   ├── database.py             # Слой доступа к данным (DatabaseManager)
│   └── translator.py           # Асинхронный переводчик и расширитель аббревиатур
├── sql/
│   ├── sqlite/schema.sql       # Схема БД для SQLite
│   └── postgres/
│       ├── schema.sql                  # Схема БД для PostgreSQL
│       ├── seed.sql                    # Начальные данные
│       ├── triggers_and_functions.sql  # Триггеры / функции
│       └── demo_queries.sql            # Демонстрационные запросы
├── scripts/
│   ├── pg_smoke.py             # Тест соединения с PostgreSQL
│   └── demo_dictionary_db.py   # Демо-сценарий работы с БД
├── database/                   # Каталог для SQLite-файла (создаётся автоматически)
├── build/                      # Артефакты сборки PyInstaller
└── venv/                       # Виртуальное окружение Python"""
    for line in tree.splitlines():
        _para(doc, line, first_indent=False)

    _section_title(doc, "4. Точка входа", page_break=True)
    _para(doc, "Файл: main.py.")
    _para(
        doc,
        "Минимальный запуск без сплеш-экрана. Создаёт QApplication, выставляет стиль Fusion, "
        "шрифт Segoe UI 10 pt, открывает главное окно DictionaryWindow и запускает цикл событий Qt.",
    )
    _para(
        doc,
        "Альтернативная точка входа со сплеш-экраном реализована внутри src/gui.py в функции main(); "
        "она используется при сборке через PyInstaller (см. dictionary.spec).",
    )

    _section_title(doc, "5. Графический интерфейс (модуль src/gui.py)", page_break=True)
    _para(
        doc,
        "Файл src/gui.py содержит всю логику пользовательского интерфейса. Ниже перечислены ключевые классы и их назначение.",
    )

    _subsection_title(doc, "5.1. Класс DictionaryWindow (QMainWindow)")
    _para(doc, "Главное окно приложения. Размер по умолчанию: 1400×800.")
    _para(doc, "Поля:")
    _bullet(doc, "db: DatabaseManager — экземпляр менеджера БД;")
    _bullet(doc, "loading_overlay: LoadingOverlay — оверлей загрузки;")
    _bullet(doc, "current_search_text: str — последний выполненный поисковый запрос (для восстановления после редактирования / удаления);")
    _bullet(doc, "search_table: QTableWidget — таблица результатов поиска;")
    _bullet(doc, "stats_label: QLabel — счётчик «Записей в словаре».")
    _para(
        doc,
        "Ключевые методы приведены в таблице 1.",
    )
    _empty(doc, 1)
    _table_caption(doc, f"Таблица 1 {DASH} Ключевые методы класса DictionaryWindow")
    _table(
        doc,
        ["Метод", "Назначение"],
        [
            ["init_ui()", "Построение интерфейса (верхняя панель, переключатели, страницы поиска и добавления)."],
            ["load_initial_data()", "Загрузка всех записей и статистики при старте."],
            ["switch_tab(index)", "Переключение между режимами «Поиск» (0) и «Добавить запись» (1)."],
            ["create_search_tab()", "Сборка страницы поиска (поле ввода, кнопка «Искать», таблица)."],
            ["create_add_tab()", "Сборка формы добавления записи."],
            ["create_action_buttons(...)", "Создание набора кнопок «Раскрыть / Ред. / Удал.» для каждой строки таблицы."],
            ["perform_search() / _do_search(text)", "Выполнение поиска (по умолчанию или с фильтром)."],
            ["display_results(results, table)", "Заполнение таблицы данными."],
            ["add_entry() / _after_add(abbr)", "Добавление новой записи и автопереход к её просмотру."],
            ["edit_entry(entry_id)", "Открытие диалога редактирования и сохранение изменений."],
            ["delete_entry(entry_id, table, row)", "Удаление записи с подтверждением."],
            ["import_from_excel()", "Полный сценарий импорта Excel (см. п. 7)."],
            ["validate_form()", "Активация кнопки «Добавить запись» при заполнении всех трёх полей."],
            ["load_stats()", "Обновление счётчика записей."],
            ["refresh_all()", "Перезагрузка таблицы и статистики."],
        ],
    )

    _subsection_title(doc, "5.2. Класс LoadingOverlay (QWidget)")
    _para(
        doc,
        "Полупрозрачный оверлей с анимированным индикатором загрузки. Используется для блокировки UI на время "
        "длительных операций (поиск, добавление, удаление, импорт). Имеет плавные анимации появления / исчезновения через QPropertyAnimation.",
    )
    _para(doc, "Методы:")
    _bullet(doc, "show_loading(message) — показать оверлей с заданным сообщением;")
    _bullet(doc, "hide_loading() — плавно скрыть.")

    _subsection_title(doc, "5.3. Класс SplashScreen (QSplashScreen)")
    _para(
        doc,
        "Загрузочный экран, отображаемый при запуске собранного .exe. Рисуется программно (QPainter + QLinearGradient), "
        "содержит надпись «Словарь Аббревиатур» и таймерный прогресс-бар (0–100 %).",
    )

    _subsection_title(doc, "5.4. Класс EditDialog (QDialog)")
    _para(
        doc,
        "Модальный диалог редактирования записи. Содержит поля «Аббревиатура» (QLineEdit), «Английский» и «Русский» (QTextEdit). "
        "Метод get_data() возвращает словарь {abbreviation, english, russian}.",
    )

    _subsection_title(doc, "5.5. Класс ViewDetailsDialog (QDialog)")
    _para(doc, "Модальный диалог просмотра полной информации о записи. Все поля доступны только для чтения.")

    _subsection_title(doc, "5.6. Класс ImportProgressDialog (QDialog)")
    _para(doc, "Диалог прогресса импорта Excel. Поддерживает:")
    _bullet(doc, "определённый прогресс (update_progress(value, max, message));")
    _bullet(doc, "неопределённый прогресс (set_indeterminate(message));")
    _bullet(doc, "отмену (cancel_btn → флаг cancelled).")

    _subsection_title(doc, "5.7. Класс AnimatedButton (QPushButton)")
    _para(
        doc,
        "Кнопка с микро-анимацией нажатия (сжатие на 95 % при mousePressEvent и возврат в mouseReleaseEvent).",
    )

    _subsection_title(doc, "5.8. Класс SearchThread (QThread) (зарезервирован)")
    _para(
        doc,
        "Вспомогательный поток для асинхронного поиска. В текущей версии поиск выполняется в основном потоке через QTimer.singleShot, "
        "но класс оставлен на будущее.",
    )

    _section_title(doc, "6. Слой доступа к данным (модуль src/database.py)", page_break=True)

    _subsection_title(doc, "6.1. Класс DatabaseManager")
    _para(doc, "Инкапсулирует работу с базой данных. Поддерживает два бэкенда:")
    _bullet(doc, "SQLite (по умолчанию). Файл — database/dictionary.db.")
    _bullet(
        doc,
        "PostgreSQL (опционально). Активируется при наличии переменной окружения DATABASE_URL или POSTGRES_DSN. Требует установленного пакета psycopg2-binary.",
    )
    _para(doc, "Поля:")
    _bullet(doc, "_backend — «sqlite» или «postgres»;")
    _bullet(doc, "_pg_dsn — строка подключения к PostgreSQL (если указана);")
    _bullet(doc, "db_path — путь к SQLite-файлу.")
    _para(doc, "Публичные методы приведены в таблице 2.")
    _empty(doc, 1)
    _table_caption(doc, f"Таблица 2 {DASH} Публичные методы класса DatabaseManager")
    _table(
        doc,
        ["Метод", "Описание"],
        [
            ["add_entry(abbreviation, english, russian) -> int", "Добавляет запись, возвращает её id."],
            ["update_entry(entry_id, abbreviation, english, russian) -> bool", "Обновляет запись, возвращает True, если что-то обновлено."],
            ["delete_entry(entry_id) -> bool", "Удаляет запись, возвращает True при успехе."],
            ["get_entry_by_id(entry_id) -> Tuple", "Возвращает запись (id, abbr, eng, rus, created_at)."],
            ["search_by_abbreviation(query) -> List[Tuple]", "Поиск по аббревиатуре (LIKE/ILIKE)."],
            ["search_by_english(query) -> List[Tuple]", "Поиск по английскому полю."],
            ["search_by_russian(query) -> List[Tuple]", "Поиск по русскому полю."],
            ["search_all_fields(query) -> List[Tuple]", "Поиск по всем трём полям одновременно."],
            ["get_all_entries() -> List[Tuple]", "Возвращает все записи, отсортированные по аббревиатуре."],
            ["get_total_count() -> int", "Количество записей."],
        ],
    )
    _para(doc, "Внутренние методы:")
    _bullet(doc, "_apply_schema(cursor) / _apply_schema_embedded(cursor) — применяет SQL-схему из sql/sqlite/schema.sql либо встроенный аналог;")
    _bullet(doc, "_ensure_defaults(cursor) — создаёт стартовые категории (RF, DSP, ANT) и пользователя local;")
    _bullet(doc, "_migrate_legacy_dictionary(cursor) — миграция данных из старой таблицы dictionary в новую dictionary_entries;")
    _bullet(doc, "create_database_from_resource() — создаёт БД из шаблона resources/empty.db при первом запуске собранного .exe.")

    _subsection_title(doc, "6.2. Поведение при первом запуске")
    _para(doc, "1. Проверяется наличие DATABASE_URL — если задан, используется PostgreSQL.")
    _para(doc, "2. Иначе создаётся каталог database/ и файл dictionary.db.")
    _para(doc, "3. Если в комплекте есть resources/empty.db, он копируется как стартовая БД.")
    _para(doc, "4. Иначе выполняется init_database(): создаются таблицы и индексы, добавляются категории/пользователь по умолчанию.")
    _para(doc, "5. В таблицу _meta записывается версия схемы (schema_version = 2).")

    _section_title(doc, "7. Сценарий импорта из Excel", page_break=True)
    _para(doc, "Реализован в методе DictionaryWindow.import_from_excel() (src/gui.py).")
    _para(doc, "Алгоритм:")
    _para(doc, "1. QFileDialog.getOpenFileName — выбор файла .xlsx / .xls.")
    _para(doc, "2. Открытие диалога ImportProgressDialog.")
    _para(
        doc,
        "3. Чтение файла через pandas.read_excel(file, header=None, dtype=str, keep_default_na=False). Заголовков нет, все столбцы читаются как строки.",
    )
    _para(doc, "4. Получение всех существующих записей из БД и формирование множества ключей в виде «abbr|eng|rus» (lowercase).")
    _para(doc, "5. Построчная обработка:")
    _bullet(doc, "колонка A → abbreviation;")
    _bullet(doc, "колонка B → english;")
    _bullet(doc, "колонка C → russian;")
    _bullet(doc, "полностью пустые строки игнорируются.")
    _para(doc, "6. Каждая строка классифицируется как «новая» или «дубликат» (сравнение ключа с множеством существующих).")
    _para(doc, "7. Пользователю показывается окно статистики:")
    _bullet(doc, "всего строк;")
    _bullet(doc, "строк с данными;")
    _bullet(doc, "новых записей;")
    _bullet(doc, "дубликатов;")
    _bullet(doc, "пустых строк.")
    _para(doc, "8. При подтверждении — импорт через DatabaseManager.add_entry(...) с прогресс-баром (обновление каждые 10 строк).")
    _para(doc, "9. По завершении — итоговое сообщение и обновление таблицы.")
    _para(doc, "Импорт можно прервать в любой момент кнопкой «Отмена»; частично загруженные записи остаются в БД.")

    _section_title(doc, "8. Модуль автоматического перевода (модуль src/translator.py)", page_break=True)
    _para(
        doc,
        "Вспомогательный модуль, не используемый главным окном напрямую. Может применяться внешними скриптами для авто-наполнения русского поля.",
    )
    _para(doc, "Класс AsyncTranslator:")
    _bullet(
        doc,
        "translate_text(text) — асинхронный перевод EN → RU через GoogleTranslator (deep_translator), с локальным кэшем и семафором (3 одновременных запроса);",
    )
    _bullet(doc, "translate_abbreviation(abbr, english) — переводит английское описание (если есть) или саму аббревиатуру;")
    _bullet(doc, "translate_batch(items, batch_size=5) — пакетный перевод списка записей с задержкой 2 секунды между батчами для соблюдения rate-limit Google.")
    _para(doc, "Класс AbbreviationExpander:")
    _bullet(doc, "словарь COMMON_ABBREVIATIONS (около 35 общеизвестных IT-сокращений: API, CPU, HTTP и т. д.);")
    _bullet(doc, "expand_abbreviation(abbr) — расшифровка по словарю;")
    _bullet(doc, "is_abbreviation(text) — эвристика: строка короче 10 символов, состоит только из заглавных букв, без пробелов.")

    _section_title(doc, "9. Структура базы данных", page_break=True)
    _para(
        doc,
        "Файл схемы: sql/sqlite/schema.sql (аналогичная схема для PostgreSQL — в sql/postgres/schema.sql). Текущая версия схемы — 2 (хранится в служебной таблице _meta).",
    )

    _subsection_title(doc, "9.1. Таблица dictionary_entries — основные записи словаря")
    _para(doc, "Структура полей приведена в таблице 3.")
    _empty(doc, 1)
    _table_caption(doc, f"Таблица 3 {DASH} Поля таблицы dictionary_entries")
    _table(
        doc,
        ["Поле", "Тип", "Описание"],
        [
            ["id", "INTEGER PK AUTOINCREMENT", "Уникальный идентификатор."],
            ["category_id", "INTEGER FK → categories(id)", "Категория (может быть NULL)."],
            ["abbreviation", "VARCHAR(100) NOT NULL", "Аббревиатура."],
            ["english", "TEXT NOT NULL", "Английское значение."],
            ["russian", "TEXT NOT NULL", "Русское значение."],
            ["created_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP", "Дата/время создания."],
        ],
    )
    _para(doc, "Индексы: idx_dict_abbr, idx_dict_english, idx_dict_russian, idx_dict_cat.")

    _subsection_title(doc, "9.2. Таблица categories — категории терминов")
    _table(
        doc,
        ["Поле", "Тип", "Описание"],
        [
            ["id", "INTEGER PK", "Идентификатор."],
            ["code", "VARCHAR(20) UNIQUE", "Короткий код (RF, DSP, ANT)."],
            ["name", "VARCHAR(100)", "Полное название."],
        ],
    )
    _para(doc, "Стартовые значения:")
    _bullet(doc, "RF — Радиочастотный тракт;")
    _bullet(doc, "DSP — Цифровая обработка сигналов;")
    _bullet(doc, "ANT — Антенны и излучение.")

    _subsection_title(doc, "9.3. Таблица users — пользователи системы")
    _table(
        doc,
        ["Поле", "Тип"],
        [
            ["id", "INTEGER PK"],
            ["login", "VARCHAR(50) UNIQUE"],
            ["password_hash", "VARCHAR(255)"],
            ["role", "VARCHAR(20)"],
            ["full_name", "VARCHAR(100)"],
            ["reg_date", "DATE DEFAULT (date('now'))"],
        ],
    )
    _para(doc, "При первом запуске создаётся пользователь local с ролью admin.")

    _subsection_title(doc, "9.4. Таблица sources — источники")
    _para(
        doc,
        "Содержит библиографические сведения о справочниках/стандартах: title, year, standard_ref, publisher, note.",
    )

    _subsection_title(doc, "9.5. Таблица entry_sources — связь записей и источников")
    _para(
        doc,
        "Many-to-many между dictionary_entries и sources. Дополнительно: page_number, clause_ref. Внешние ключи: entry_id ON DELETE CASCADE, source_id ON DELETE RESTRICT.",
    )

    _subsection_title(doc, "9.6. Таблица import_batches — журнал партий импорта")
    _para(doc, "Хранит сведения о каждой операции импорта Excel: имя файла, дата, добавлено / пропущено строк, статус.")

    _subsection_title(doc, "9.7. Таблица audit_log — журнал аудита")
    _para(doc, "Универсальная таблица для логирования действий: entity_type, entity_id, action, event_time, details.")

    _subsection_title(doc, "9.8. Таблица _meta — служебная")
    _para(doc, "Используется для хранения версии схемы (schema_version) и других технических параметров.")

    _section_title(doc, "10. Установка и развёртывание", page_break=True)

    _subsection_title(doc, "10.1. Запуск из исходного кода")
    _para(doc, "1. Установить Python 3.10+.")
    _para(doc, "2. В каталоге Dictionary_app создать виртуальное окружение: python -m venv venv.")
    _para(doc, "3. Активировать: venv\\Scripts\\activate.")
    _para(
        doc,
        "4. Установить зависимости: pip install PyQt5 pandas openpyxl deep-translator aiohttp (для PostgreSQL дополнительно pip install psycopg2-binary).",
    )
    _para(doc, "5. Запустить: python main.py.")

    _subsection_title(doc, "10.2. Сборка .exe (PyInstaller)")
    _para(doc, "В корне проекта присутствуют конфиги dictionary.spec и Словарь.spec. Сборка:")
    _para(doc, "pyinstaller dictionary.spec", first_indent=False)
    _para(doc, "Артефакты появляются в каталоге build/dictionary/ или build/Словарь/. Готовый исполняемый файл — внутри dist/.")

    _subsection_title(doc, "10.3. Запуск с PostgreSQL")
    _para(doc, "1. Поднять контейнер: docker compose up -d (использует docker-compose.yml).")
    _para(doc, "2. Скопировать .env.example → .env.")
    _para(doc, "3. Установить переменную окружения:")
    _para(doc, "set DATABASE_URL=postgresql://dict:dict_secret@localhost:5432/dictionary_rf", first_indent=False)
    _para(doc, "4. Запустить программу — DatabaseManager автоматически переключится на PostgreSQL.")

    _section_title(doc, "11. Конфигурация через переменные окружения", page_break=True)
    _para(doc, "Перечень переменных приведён в таблице 4.")
    _empty(doc, 1)
    _table_caption(doc, f"Таблица 4 {DASH} Переменные окружения")
    _table(
        doc,
        ["Переменная", "Назначение", "Пример"],
        [
            ["DATABASE_URL", "Строка подключения к PostgreSQL (приоритет 1).", "postgresql://dict:dict_secret@localhost:5432/dictionary_rf"],
            ["POSTGRES_DSN", "Альтернативное имя той же переменной (приоритет 2).", "то же"],
        ],
    )
    _para(doc, "Если ни одна из переменных не задана — используется SQLite.")

    _section_title(doc, "12. Зависимости", page_break=True)
    _para(doc, "Обязательные:")
    _bullet(doc, "PyQt5 — графический интерфейс;")
    _bullet(doc, "pandas, openpyxl — чтение Excel.")
    _para(doc, "Опциональные:")
    _bullet(doc, "psycopg2-binary — поддержка PostgreSQL;")
    _bullet(doc, "deep-translator, aiohttp — модуль translator.py.")
    _para(doc, "Сборка:")
    _bullet(doc, "pyinstaller — упаковка в .exe.")

    _section_title(doc, "13. Безопасность и ограничения", page_break=True)
    _bullet(
        doc,
        "Программа не реализует разграничение прав пользователей в текущем GUI (таблица users присутствует в схеме, но используется как заглушка).",
    )
    _bullet(doc, "Все операции выполняются от имени локального процесса.")
    _bullet(
        doc,
        "Поле abbreviation не имеет уникального ограничения — теоретически возможны дубликаты с одинаковой аббревиатурой, но разными расшифровками. Дубликаты по полному ключу (abbr + eng + rus) при импорте отсеиваются автоматически.",
    )
    _bullet(doc, "Резервное копирование выполняется вручную копированием файла database/dictionary.db.")

    _section_title(doc, "14. Журналирование", page_break=True)
    _bullet(doc, "Ошибки SQL и импорта выводятся в стандартный поток вывода (stderr) через print(...) и traceback.print_exc().")
    _bullet(doc, "Таблица audit_log зарезервирована для будущего расширения (запись истории изменений).")

    _section_title(doc, "Лист регистрации изменений", page_break=True)
    _table(
        doc,
        ["Изм.", "Изменённые разделы", "Листов всего", "Листов измен.", "№ докум.", "Подп.", "Дата"],
        [["…", "…", "…", "…", "…", "…", "…"]],
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    build(root / "ТД_Программа_База_данных.docx")
    build(root / "TD_Dictionary_app.docx")
