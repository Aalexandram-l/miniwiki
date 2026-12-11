#!/usr/bin/env python3
"""Поиск опасных конструкций в коде MiniWiki.

Запуск из корня репозитория: python .gigacode/skills/security-review/scripts/grep_dangerous.py [корень]
Код возврата: 0 нет находок, 1 есть находки.
"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", ".gigacode", "tests", ".pytest_cache"}

RULES = [
    ("sql-fstring", r"""execute\w*\(\s*f["']""", "SQL в f-строке: используйте параметры ?"),
    ("sql-concat", r"""execute\w*\(\s*["'][^"']*["']\s*[+%]""", "SQL через конкатенацию или %: используйте параметры ?"),
    ("sql-format", r"""execute\w*\([^)]*\.format\(""", "SQL через .format(): используйте параметры ?"),
    ("jinja-safe", r"""\|\s*safe\b""", "|safe в шаблоне: допустимо только для результата render_markdown()"),
    ("markup", r"""\bMarkup\(""", "Markup(): проверьте, что данные очищены render_markdown()"),
    ("eval-exec", r"""\b(eval|exec)\(""", "eval/exec запрещены"),
    ("shell", r"""subprocess\.\w+\([^)]*shell\s*=\s*True|os\.system\(""", "запуск оболочки"),
    ("weak-hash", r"""hashlib\.(md5|sha1|sha256)\(""", "хеширование паролей только argon2/bcrypt"),
    ("pickle", r"""\bpickle\.loads?\(""", "pickle на недоверенных данных"),
    ("yaml-load", r"""\byaml\.load\(""", "используйте yaml.safe_load"),
    ("secret-literal", r"""(?i)(secret_key|password|passwd|api_key|token)\s*=\s*["'][^"'\s]{6,}["']""", "возможный секрет в коде: только из окружения"),
    ("debug-on", r"""debug\s*=\s*True""", "debug=True в рабочем коде"),
    ("raw-html-md", r"""MarkdownIt\(\s*["']commonmark["']""", "preset commonmark разрешает сырой HTML: используйте js-default"),
]
COMPILED = [(n, re.compile(p), m) for n, p, m in RULES]
EXTS = {".py", ".html", ".jinja", ".j2", ".yml", ".yaml", ".toml"}


def scan(path: Path):
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (UnicodeDecodeError, OSError):
        return
    for i, line in enumerate(lines, 1):
        if "nosec" in line:
            continue
        for name, rx, msg in COMPILED:
            if rx.search(line):
                yield name, i, line.strip(), msg


def main() -> int:
    found = 0
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or path.suffix not in EXTS:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        for name, line_no, text, msg in scan(path):
            found += 1
            print(f"{path}:{line_no}: [{name}] {msg}\n    {text[:120]}")
    if found:
        print(f"\nНайдено проблем: {found}. Строку можно пометить комментарием 'nosec' только с обоснованием.")
        return 1
    print("Опасных конструкций не найдено.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
