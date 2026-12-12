#!/usr/bin/env bash
# Usage:  bash code/build_submission.sh draft   # red VERIFY notes shown; always builds
#         bash code/build_submission.sh final   # refuses while the audit finds errors or any VERIFY / red field remains
# Needs pdflatex with IEEEtran.cls (TeX Live: tlmgr install ieeetran; Overleaf has it) and pdfinfo.
set -euo pipefail
MODE="${1:-draft}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [ "$MODE" = "final" ]; then
  python3 code/audit_manuscript.py paper/main.tex || { echo "FINAL BUILD REFUSED: fix the errors above (see docs/AUDIT_REPORT.md)."; exit 1; }
  python3 code/audit_figures.py paper/main.tex paper/figures || { echo "FINAL BUILD REFUSED: figures disagree with the manuscript."; exit 1; }
  grep -q "All compared values match" docs/verify_numbers_log.txt 2>/dev/null || { echo "FINAL BUILD REFUSED: run  python code/verify_numbers.py preds  and get 'All compared values match'."; exit 1; }
  grep -q '\\tofill{' paper/cover_letter.tex && { echo "FINAL BUILD REFUSED: red fields remain in paper/cover_letter.tex"; exit 1; }
  printf '\\draftfalse\n' > paper/mode.tex
else
  printf '\\drafttrue\n' > paper/mode.tex
fi
cd paper
tex() { pdflatex -interaction=nonstopmode -halt-on-error "$1.tex" >/dev/null || { echo "LaTeX error in $1.tex: see paper/$1.log"; exit 1; }; }
tex main; tex main; tex main
printf '%s' "$(pdfinfo main.pdf | awk '/^Pages/{print $2}')" > pages.tex
tex cover_letter; tex cover_letter
echo "Built paper/main.pdf ($(cat pages.tex) pages) and paper/cover_letter.pdf in $MODE mode"
if [ "$MODE" = "final" ]; then
  python3 ../code/audit_manuscript.py main.tex --pdf main.pdf | tail -1
  OUT="$ROOT/submission"; rm -rf "$OUT"; mkdir -p "$OUT/src/figures"
  cp main.pdf "$OUT/manuscript.pdf"; cp cover_letter.pdf "$OUT/cover_letter.pdf"
  cp main.tex refs.tex mode.tex Picture1.jpg "$OUT/src/"; cp figures/*.pdf "$OUT/src/figures/"
  (cd "$OUT" && zip -qr latex_source.zip src && rm -rf src)
  echo "Upload from $OUT: manuscript.pdf, cover_letter.pdf, latex_source.zip (+ the RST-AMFT PDF as supplemental file)"
fi
