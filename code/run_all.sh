#!/usr/bin/env bash
# Rebuild values from preds/ and compile the paper. Run from anywhere.
set -euo pipefail
cd "$(dirname "$0")/.."
python code/fill_values.py preds
python code/values_to_tex.py
cd paper
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
echo "Built paper/main.pdf"
