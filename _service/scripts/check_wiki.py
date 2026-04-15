from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
SCAN_DIRS = [
    ROOT / "entities",
    ROOT / "topics",
    ROOT / "_service" / "sources",
    ROOT / "_service" / "claims",
]
LINK_RE = re.compile(r"\[\[([^\]]+)\]\]")

def iter_md_files():
    for base in SCAN_DIRS:
        if not base.exists():
            continue
        for path in base.rglob("*.md"):
            yield path

def file_has_frontmatter(text: str) -> bool:
    return text.startswith("---\n") or text.startswith("---\r\n")

def collect_titles():
    titles = {}
    for path in iter_md_files():
        titles[path.stem] = path
    return titles

def check_frontmatter():
    errors = []
    for path in iter_md_files():
        text = path.read_text(encoding="utf-8", errors="replace")
        if not file_has_frontmatter(text):
            errors.append(f"[frontmatter] Нет YAML-frontmatter: {path.relative_to(ROOT)}")
    return errors

def check_links():
    errors = []
    titles = collect_titles()
    for path in iter_md_files():
        text = path.read_text(encoding="utf-8", errors="replace")
        for raw_link in LINK_RE.findall(text):
            target = raw_link.split("|", 1)[0].strip()
            if "#" in target:
                target = target.split("#", 1)[0].strip()
            if not target:
                continue
            if target not in titles:
                errors.append(f"[wikilink] Битая ссылка {target!r} в {path.relative_to(ROOT)}")
    return errors

def main():
    errors = []
    errors.extend(check_frontmatter())
    errors.extend(check_links())

    print("Проверка wiki...")
    if errors:
        print(f"Найдено проблем: {len(errors)}")
        for err in errors:
            print(err)
        sys.exit(1)
    else:
        print("Ошибок не найдено.")
        sys.exit(0)

if __name__ == "__main__":
    main()
