# llm-wiki

## Obsidian + Codex

`llm-wiki` — это Obsidian-совместимая markdown-wiki, которую Codex поддерживает как накопительный артефакт знаний. 
Паттерн https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f

## Структура

```text
llm-wiki/
  AGENTS.md
  README.md
  inbox/
  entities/
  topics/
  _service/
    inbox_done/
    inbox_failed/
    sources/
    claims/
    templates/
    scripts/
```

- `inbox/` — входящие сырые материалы для ingest.
- `entities/` — канонические страницы сущностей: систем, сервисов, компонентов, ролей, объектов.
- `topics/` — канонические страницы тем и крупных предметных областей.
- `_service/inbox_done/` — успешно обработанные входящие файлы.
- `_service/inbox_failed/` — входящие файлы, обработка которых завершилась ошибкой.
- `_service/sources/` — заметки по источникам и слой provenance для wiki.
- `_service/claims/` — атомарные утверждения, привязанные к источникам.
- `_service/templates/` — шаблоны markdown-страниц для wiki.
- `_service/scripts/` — служебные скрипты watcher’а, валидации и автоматизации.

## Установка

### 1. Установи Codex CLI

```bash
npm install -g @openai/codex
```

### 2. Войди в Codex CLI

```bash
codex login
```

### 3. Установи Python-зависимости

macOS / Linux:

```bash
python3 -m venv venv
source venv/bin/activate
pip install watchdog
```

## Запуск проверки

```bash
python _service/scripts/check_wiki.py
```

Линтер запускается автоматически после ингеста

## Запуск watcher

```bash
python _service/scripts/watch_inbox.py
```

## Как проверить авто-ingest

1. Запусти watcher
2. Создай новый файл в `inbox/`, например `inbox/test.md`
3. Добавь в него строку `ingest-it`
4. Сохрани файл
5. Watcher должен:
   - увидеть файл
   - запустить Codex
   - перенести файл в `_service/inbox_done/` при успехе
   - или в `_service/inbox_failed/` при ошибке

## Пример тестового файла

```md
# Тестовый источник

LLM Wiki должен обновлять канонические страницы, а не создавать loose summaries.
Если новый источник расходится со старым, противоречие надо явно сохранить.

ingest-it
```

В конфиге Obsidian можно включить игнор некоторых Wiki файлов (claims, sources), для удобства визуализации графа