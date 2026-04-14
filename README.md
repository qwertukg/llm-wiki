# llm-wiki

`llm-wiki` — это Obsidian-совместимая markdown-wiki, которую Codex поддерживает как **накопительный артефакт знаний**.

Это не обычный RAG и не просто чат по заметкам.
Главная идея: **сырой материал превращается в канонические страницы wiki**, а не складируется как куча кратких пересказов.

## Что лежит в основе

Главная схема работы описана в файле `AGENTS.md`.

Именно его должен читать Codex как главный контракт репозитория.

Дополнительные частные процедуры лежат в:
- `.agents/skills/wiki-ingest/SKILL.md`
- `.agents/skills/wiki-normalize/SKILL.md`
- `.agents/skills/wiki-answer/SKILL.md`

## Структура

```text
llm-wiki/
  AGENTS.md
  README.md

  inbox/
  inbox_done/
  inbox_failed/

  sources/
  entities/
  topics/
  claims/

  templates/
  scripts/

  .agents/
    skills/
      wiki-ingest/
      wiki-normalize/
      wiki-answer/
```

## Назначение каталогов

- `inbox/` — сюда кладутся сырые материалы для ingest
- `inbox_done/` — сюда уходит все, что успешно ingested
- `inbox_failed/` — сюда уходит все, что не удалось корректно обработать
- `sources/` — заметки по источникам
- `entities/` — канонические сущности
- `topics/` — канонические темы
- `claims/` — атомарные утверждения
- `templates/` — шаблоны заметок
- `scripts/` — автоматизация ingest и проверка целостности wiki

## Установка

### 1. Установи Obsidian

Установи Obsidian обычным способом для своей ОС.

После этого:
- открой Obsidian
- выбери **Open folder as vault**
- укажи папку `llm-wiki`

### 2. Установи Codex CLI

```bash
npm install -g @openai/codex
```

Дальше авторизуйся одним из способов:

#### Вариант A — вход через аккаунт

```bash
codex login
```

#### Вариант B — через API key

```bash
export OPENAI_API_KEY=...
```

На Windows PowerShell:

```powershell
$env:OPENAI_API_KEY="..."
```

### 3. Установи Python-зависимости для watcher'а

```bash
python3 -m venv venv
source venv/bin/activate
pip install watchdog pyyaml
```

На Windows:

```powershell
python -m venv venv
venv\Scripts\activate
pip install watchdog pyyaml
```

## Базовый запуск

### Ручной ingest одного файла

Положи файл, например, сюда:

```text
inbox/example-source.md
```

Потом выполни:

```bash
codex exec 'Ingest "inbox/example-source.md" using $wiki-ingest. Обнови wiki строго по AGENTS.md: создай или обнови source note, обнови канонические страницы сущностей и тем, зафиксируй provenance, противоречия и открытые вопросы, затем запусти валидацию.'
```

### Запуск авто-ingest watcher'а

```bash
python scripts/watch_inbox.py
```

После этого любой новый файл в `inbox/` будет автоматически отправляться на ingest через `codex exec`.

### Нормализация wiki

```bash
codex exec 'Приведи wiki в порядок с помощью $wiki-normalize. Объедини дубли, исправь битые ссылки, унифицируй названия и алиасы, сохрани provenance и запусти валидацию.'
```

### Ответ из wiki

```bash
codex exec 'Ответь на вопрос "Что это за репозиторий?" с помощью $wiki-answer. Сначала опирайся на поддерживаемые страницы wiki, в источники лезь только если есть пробелы, а найденные пробелы сначала внеси в wiki.'
```

## Как выглядит рабочий цикл

1. Ты бросаешь сырой материал в `inbox/`
2. Watcher вызывает `codex exec`
3. Codex:
   - читает файл
   - создает или обновляет заметку в `sources/`
   - извлекает сущности, темы, claims
   - обновляет существующие канонические страницы
   - фиксирует противоречия и открытые вопросы
   - запускает проверку wiki
4. Исходный файл переносится:
   - в `inbox_done/`, если ingest успешен
   - в `inbox_failed/`, если ingest завершился ошибкой

## Пример

### Шаг 1. Положи новый материал

```text
inbox/karpathy-llm-wiki.md
```

### Шаг 2. Запусти ingest вручную или watcher

### Шаг 3. После обработки у тебя могут появиться или обновиться:

```text
sources/SRC-karpathy-llm-wiki.md
topics/LLM Wiki.md
entities/Knowledge Artifact.md
claims/CLM-karpathy-llm-wiki-001.md
```

### Шаг 4. Открой vault в Obsidian

Теперь ты работаешь не с сырым текстом, а с уже накопленной и связанной wiki.

## Что важно помнить

- `AGENTS.md` — главный файл поведения для Codex
- skills — только уточняют частные режимы работы
- источник истины здесь — обычные markdown-файлы
- цель работы агента — не разово ответить, а улучшить wiki

## Рекомендуемый `.gitignore`

В репозитории уже есть базовый `.gitignore`, но при необходимости его можно расширять.

## Минимальная проверка после установки

1. Открой `llm-wiki` как vault в Obsidian
2. Убедись, что папки видны
3. Выполни:

```bash
python scripts/check_wiki.py
```

4. Положи тестовый файл в `inbox/`
5. Выполни ручной ingest через `codex exec`
6. Убедись, что появились изменения в `sources/`, `entities/`, `topics/` или `claims/`
