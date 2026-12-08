#!/usr/bin/env python3
"""paper/values.txt -> paper/values.tex (only non-empty keys are defined; the rest stay red TODOs).

Usage (from the repository root):  python code/values_to_tex.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PAPER = os.path.join(HERE, "..", "paper")

out = []
for line in open(os.path.join(PAPER, "values.txt"), encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    k, v = line.split("=", 1)
    if v.strip():
        out.append("\\expandafter\\def\\csname v@%s\\endcsname{%s}" % (k.strip(), v.strip()))
open(os.path.join(PAPER, "values.tex"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print(len(out), "values defined")
