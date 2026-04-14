from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
INBOX = ROOT / "inbox"
DONE = ROOT / "_service/inbox_done"
FAILED = ROOT / "_service/inbox_failed"

INGEST_MARKER = "ingest-it"

for p in [INBOX, DONE, FAILED]:
    p.mkdir(parents=True, exist_ok=True)


class InboxHandler(FileSystemEventHandler):
    def on_modified(self, event):
        if event.is_directory:
            return

        src = Path(event.src_path)

        # Обрабатываем только markdown-файлы
        # if src.suffix.lower() != ".md":
        #     print(f"[watcher] Пропуск, не markdown: {src.name}")
        #     return

        # Небольшая пауза, чтобы файл успел полностью дописаться на диск
        time.sleep(1.0)

        try:
            content = src.read_text(encoding="utf-8")
        except Exception as e:
            print(f"[watcher] Не удалось прочитать файл {src.name}: {e}")
            return

        # Ингест запускается только если в файле есть ключевое слово
        if INGEST_MARKER not in content:
            print(f"[watcher] Пропуск, нет маркера '{INGEST_MARKER}': {src.name}")
            return

        prompt = (
            f'Ingest "{src.as_posix()}" using $wiki-ingest. '
            'Обнови wiki строго по AGENTS.md: создай или обнови заметку источника, '
            'обнови канонические страницы сущностей и тем, при необходимости создай claims, '
            'зафиксируй provenance, противоречия и открытые вопросы, затем запусти валидацию.'
        )

        print(f"[watcher] Обработка: {src.name}")

        try:
            result = subprocess.run(
                [
                    "codex",
                    "exec",
                    "--sandbox",
                    "danger-full-access",
                    prompt,
                ],
                cwd=str(ROOT),
                capture_output=True,
                text=True
            )
        except FileNotFoundError:
            print("[watcher] Ошибка: команда 'codex' не найдена. Установи Codex CLI.")
            return

        if result.returncode == 0:
            target = DONE / src.name
            try:
                src.rename(target)
            except Exception as e:
                print(f"[watcher] Не удалось переместить файл в inbox_done: {e}")
            print(f"[watcher] Успешно: {src.name}")
        else:
            print("[watcher] Codex завершился с ошибкой:")
            if result.stdout:
                print(result.stdout)
            if result.stderr:
                print(result.stderr)

            target = FAILED / src.name
            try:
                src.rename(target)
            except Exception as e:
                print(f"[watcher] Не удалось переместить файл в inbox_failed: {e}")


def main():
    print("[watcher] Запуск наблюдения за inbox/")
    print("[watcher] Режим Codex: danger-full-access")
    print(f"[watcher] Ингест только для файлов с маркером: {INGEST_MARKER}")
    observer = Observer()
    handler = InboxHandler()
    observer.schedule(handler, str(INBOX), recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\n[watcher] Остановка...")
        observer.stop()
    observer.join()


if __name__ == "__main__":
    main()