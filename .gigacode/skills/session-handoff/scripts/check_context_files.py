#!/usr/bin/env python3
"""Проверка файлов памяти docs/ai. Запуск из корня репозитория. Код 1 при ошибках."""
import re
import sys
from pathlib import Path

base = Path("docs/ai")
errors = []

for name in ("PROJECT.md", "PROGRESS.md", "DECISIONS.md", "GOTCHAS.md"):
    if not (base / name).is_file():
        errors.append(f"нет файла {base / name}")

project = base / "PROJECT.md"
if project.is_file():
    n = len(project.read_text(encoding="utf-8").splitlines())
    if n > 100:
        errors.append(f"PROJECT.md: {n} строк, лимит 100")

progress = base / "PROGRESS.md"
if progress.is_file():
    text = progress.read_text(encoding="utf-8")
    for section in ("## Сделано", "## В работе", "## Дальше"):
        if section not in text:
            errors.append(f"PROGRESS.md: нет раздела '{section}'")
    if re.search(r"<(ДАТА|ГГГГ-ММ-ДД)>", text):
        errors.append("PROGRESS.md: не заполнена дата обновления")

if errors:
    print("\n".join("ОШИБКА: " + e for e in errors))
    sys.exit(1)
print("Файлы памяти в порядке.")
