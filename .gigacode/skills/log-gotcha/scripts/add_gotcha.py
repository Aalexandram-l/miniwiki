#!/usr/bin/env python3
"""Добавляет запись в docs/ai/GOTCHAS.md. Использование: add_gotcha.py ЗАГОЛОВОК СИМПТОМ ПРИЧИНА РЕШЕНИЕ"""
import re
import sys
from pathlib import Path

if len(sys.argv) != 5:
    sys.exit("Использование: add_gotcha.py ЗАГОЛОВОК СИМПТОМ ПРИЧИНА РЕШЕНИЕ")

title, symptom, cause, fix = (a.strip() for a in sys.argv[1:])
path = Path("docs/ai/GOTCHAS.md")
text = path.read_text(encoding="utf-8") if path.exists() else "# GOTCHAS\n"
numbers = [int(m) for m in re.findall(r"^## G(\d+)\.", text, flags=re.M)]
num = max(numbers, default=0) + 1
entry = f"\n## G{num}. {title}\nСимптом: {symptom}. Причина: {cause}. Решение: {fix}.\n"
path.write_text(text.rstrip("\n") + "\n" + entry, encoding="utf-8")
print(f"Добавлена запись G{num}")
