from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import subprocess
import time
import sys
import re

ROOT = Path(__file__).resolve().parents[2]
INBOX = ROOT / "inbox"
DONE = ROOT / "_service" / "inbox_done"
FAILED = ROOT / "_service" / "inbox_failed"

INGEST_MARKER = "ingest-it"
DEBOUNCE_SECONDS = 2.0

for p in [INBOX, DONE, FAILED]:
    p.mkdir(parents=True, exist_ok=True)


class InboxHandler(FileSystemEventHandler):
    def __init__(self):
        self.last_processed_at = {}

    def on_created(self, event):
        self._handle_event(event, is_created=True)

    def on_modified(self, event):
        self._handle_event(event, is_created=False)

    def _handle_event(self, event, is_created: bool):
        if event.is_directory:
            return

        src = Path(event.src_path)

        if not src.exists():
            return

        now = time.time()
        last_time = self.last_processed_at.get(str(src), 0.0)
        if now - last_time < DEBOUNCE_SECONDS:
            return
        self.last_processed_at[str(src)] = now

        # Даем файлу дописаться на диск
        time.sleep(0.5)

        if not src.exists():
            return

        is_markdown = src.suffix.lower() == ".md"

        # Для НЕ markdown ingest только при создании файла
        if not is_markdown and not is_created:
            return

        # Для markdown ingest только при наличии маркера
        if is_markdown:
            try:
                content = src.read_text(encoding="utf-8")
            except Exception as e:
                print(f"[watcher] Не удалось прочитать файл {src.name}: {e}")
                return

            if INGEST_MARKER not in content:
                print(f"[watcher] Пропуск, нет маркера '{INGEST_MARKER}': {src.name}")
                return
        else:
            print(f"[watcher] Не markdown-файл, ingest по факту создания: {src.name}")

        prompt = (
            f'Ingest "{src.as_posix()}". '
            'Работай строго по AGENTS.md. '
            'Создай или обнови заметку источника в _service/sources, '
            'обнови канонические страницы в entities и topics, '
            'при необходимости создай claims в _service/claims, '
            'зафиксируй provenance, противоречия и открытые вопросы.'
        )

        if is_markdown:
            print(f"[watcher] Найден маркер '{INGEST_MARKER}' в {src.name}")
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

        self._print_token_usage(result.stdout, result.stderr)

        if result.returncode != 0:
            print("[watcher] Codex завершился с ошибкой:")
            if result.stdout:
                print(result.stdout)
            if result.stderr:
                print(result.stderr)
            self._move_to_failed(src)
            return

        print(f"[watcher] Ingest завершен: {src.name}")
        print("[watcher] Запуск валидации...")

        validation_cmd = self._build_validation_command()
        try:
            validation = subprocess.run(
                validation_cmd,
                cwd=str(ROOT),
                capture_output=True,
                text=True
            )
        except FileNotFoundError:
            print("[watcher] Ошибка: не удалось запустить Python для валидации.")
            self._move_to_failed(src)
            return

        if validation.stdout:
            print(validation.stdout)
        if validation.stderr:
            print(validation.stderr)

        if validation.returncode != 0:
            print(f"[watcher] Валидация не пройдена: {src.name}")
            self._move_to_failed(src)
            return

        target = DONE / src.name
        try:
            if src.exists():
                src.rename(target)
            print(f"[watcher] Успешно: {src.name}")
        except Exception as e:
            print(f"[watcher] Не удалось переместить файл в inbox_done: {e}")

    def _build_validation_command(self):
        python_cmd = "python3" if sys.platform != "win32" else "python"
        return [python_cmd, "_service/scripts/check_wiki.py"]

    def _move_to_failed(self, src: Path):
        target = FAILED / src.name
        try:
            if src.exists():
                src.rename(target)
        except Exception as e:
            print(f"[watcher] Не удалось переместить файл в inbox_failed: {e}")

    def _print_token_usage(self, stdout: str, stderr: str):
        text = "\n".join(x for x in [stdout, stderr] if x)

        if not text:
            return

        text = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", text)
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        m = re.search(r"tokens used\s*\n\s*([0-9][0-9,]*)", text, re.IGNORECASE)
        if m:
            print(f"[watcher] Потрачено токенов: {m.group(1)}")
            return

        m = re.search(r"tokens used\s*[: ]\s*([0-9][0-9,]*)", text, re.IGNORECASE)
        if m:
            print(f"[watcher] Потрачено токенов: {m.group(1)}")
            return

    def main_debug_tail(self, stdout: str, stderr: str):
        text = "\n".join(x for x in [stdout, stderr] if x)
        if text:
            print(text[-1000:])


def main():
    print("[watcher] Запуск наблюдения за inbox/")
    print("[watcher] Режим Codex: danger-full-access")
    print(f"[watcher] Markdown ingest только для файлов с маркером: {INGEST_MARKER}")
    print("[watcher] Любой не-markdown документ ingest'ится сразу при создании")
    print("[watcher] Валидация запускается автоматически после успешного ingest")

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