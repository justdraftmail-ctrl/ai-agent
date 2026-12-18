# Academic Research Agent — рекомендательные системы

Локальный учебный ИИ-агент для поиска и анализа научных статей о рекомендательных системах.

## Что умеет минимальная версия

1. Извлекает текст из PDF с сохранением номера страницы.
2. Создаёт фрагменты (chunks), embeddings и векторный индекс ChromaDB.
3. Загружает `data/ontology.owl`, строит граф знаний NetworkX.
4. Предоставляет инструменты: семантический поиск, BM25, поиск по графу.
5. Работает по упрощённому ReAct-циклу: Decide → Act → Observe → Answer.
6. Хранит историю и эпизоды диалога в JSON.
7. Поднимает отдельный MCP-сервер с инструментом поиска публикаций OpenAlex.
8. Использует локальную LLM через Ollama.

> Важно: положите собственный `ontology.owl` в `data/ontology.owl`, а PDF-файлы — в `data/pdf/`.
> Репозиторий не содержит ваших PDF и не подменяет исходную онтологию демонстрационными данными.

## Архитектура

```text
PDF ──> PyMuPDF ──> chunks.jsonl ──> Sentence Transformers ──> ChromaDB
                                      └───────────────────────> BM25

ontology.owl ──> RDFLib ──> NetworkX Knowledge Graph

Пользователь ──> Agent (Ollama / Llama)
                    ├── vector_search
                    ├── bm25_search
                    ├── graph_search
                    └── openalex_search ──MCP──> OpenAlex API

Agent ──> Memory (buffer + episodic records) ──> ответ с источниками
```

## 1. Требования

- Windows 10/11, Python 3.11 (рекомендуется).
- Ollama.
- Интернет для установки библиотек, скачивания embedding-модели и обращения к OpenAlex.
- Для локальной Llama желательно 8–16 GB RAM; скорость зависит от компьютера.

## 2. Установка на Windows (PowerShell)

Откройте PowerShell в корне проекта:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Если PowerShell запрещает активацию окружения, выполните для текущего окна:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Установите Ollama с официального сайта https://ollama.com/download/windows, затем в терминале:

```powershell
ollama pull llama3.2
ollama serve
```

Оставьте `ollama serve` запущенным. В другом терминале проверьте:

```powershell
ollama run llama3.2
```

Если модель не помещается в память, попробуйте меньшую доступную модель Ollama. Модель можно заменить через `OLLAMA_MODEL` в `.env`.

## 3. Подготовка данных

Структура:

```text
data/
├── ontology.owl       # скопируйте сюда вашу OWL-онтологию
├── pdf/
│   ├── recsys_music.pdf
│   ├── recsys_issues.pdf
│   └── ...
└── processed/         # создаётся автоматически
```

Создайте `.env`:

```powershell
Copy-Item .env.example .env
```

Скопируйте ваш файл `ontology.owl` в `data/ontology.owl` и все PDF в `data/pdf/`.

## 4. Индексация PDF и онтологии

Из корня проекта:

```powershell
python -m src.ingest
```

Команда:
- извлечёт текст из PDF;
- сохранит `data/processed/chunks.jsonl`;
- создаст локальный индекс ChromaDB в `data/chroma`;
- загрузит OWL и сохранит граф в `data/processed/knowledge_graph.graphml`.

При первом запуске Sentence Transformers скачает embedding-модель `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. Если модель недоступна, проверьте подключение к Hugging Face или настройте локальный путь к модели.

## 5. Запуск агента

В первом терминале должен работать Ollama. Во втором:

```powershell
python -m src.main
```

Пример вопросов:
- `Какие методы используются для решения проблемы холодного старта?`
- `Какие метрики рассматриваются в статье recsys_issues.pdf?`
- `Найди публикации, в которых рассматривается гибридная фильтрация.`
- `Найди новые публикации OpenAlex о рекомендательных системах на основе сессий.`

Команды в чате:
- `/clear` — очистить историю текущего диалога;
- `/exit` — выйти.

## 6. MCP-сервер OpenAlex

Сервер запускается отдельно:

```powershell
python -m src.mcp.openalex_server
```

Он использует транспорт stdio и предназначен для подключения MCP-клиентом агента. Сам агент запускает сервер как дочерний процесс при вызове OpenAlex-инструмента. Отдельно держать сервер запущенным не требуется.

OpenAlex API: https://docs.openalex.org/
Для вежливого доступа можно указать `OPENALEX_EMAIL` в `.env`.

## 7. Как устроен цикл агента

1. **Decide / Think** — LLM получает вопрос и список доступных инструментов, выбирает один или несколько.
2. **Act** — агент вызывает выбранный инструмент.
3. **Observe** — получает найденные фрагменты, узлы графа или результаты OpenAlex.
4. **Update memory** — записывает запрос, наблюдения и ответ в память.
5. **Answer** — LLM формирует ответ с указанием файлов и страниц.

Это учебная, ограниченная реализация ReAct: модель выбирает инструмент, но число итераций ограничено, чтобы избежать бесконечного цикла.

## 8. Паттерны памяти

- **Buffer memory** — последние сообщения диалога; помогает сохранять контекст текущего разговора.
- **Episodic memory** — записи о завершённых запросах и найденных источниках; помогает повторно использовать прошлые результаты.
- **Semantic memory** — устойчивые факты/заметки. В этой минимальной версии семантическое знание в первую очередь хранится в OWL-графе и векторном индексе документов, а не генерируется автоматически из каждого ответа.

JSON-память — учебный вариант. Для большой истории её можно заменить SQLite.

## 9. Структура проекта

```text
academic_research_agent/
├── data/
│   ├── pdf/
│   ├── ontology.owl
│   └── processed/
├── src/
│   ├── agent.py
│   ├── config.py
│   ├── ingest.py
│   ├── main.py
│   ├── llm.py
│   ├── memory.py
│   ├── tools/
│   │   ├── pdf_search.py
│   │   └── graph_search.py
│   └── mcp/
│       ├── openalex_server.py
│       └── openalex_client.py
├── docs/
│   ├── architecture.md
│   └── defense_notes.md
├── tests/
├── requirements.txt
├── .env.example
└── README.md
```

## 10. Известные ограничения

- PDF со сканами без текстового слоя потребуют OCR (например, Tesseract); этот этап не включён в минимальную версию.
- Извлечение текста не означает автоматическое извлечение новых фактов в онтологию. Сейчас граф строится из уже размеченной OWL-онтологии.
- Ответы LLM могут содержать ошибки; проверяйте цитируемые фрагменты PDF.
- OpenAlex — внешний источник метаданных научных работ, а не замена локальному корпусу PDF.
- Векторный индекс и embeddings создаются локально, но при первом запуске модель embeddings скачивается.
