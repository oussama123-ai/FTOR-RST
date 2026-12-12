#!/usr/bin/env bash
# Build ../FTOR-RST_full_code_v4.zip from this directory (run from anywhere).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "${ROOT}/.."
rm -f FTOR-RST_full_code_v4.zip
zip -rq FTOR-RST_full_code_v4.zip "$(basename "${ROOT}")" \
  -x "*/preds/*.csv" -x "*/__pycache__/*" -x "*/paper/*.aux" -x "*/paper/*.log" -x "*/paper/*.out" \
  -x "*/paper/main.pdf" -x "*/paper/cover_letter.pdf" -x "*/paper/mode.tex" -x "*/paper/pages.tex" -x "*/submission/*" -x "*/.git/*"
echo "Wrote $(pwd)/FTOR-RST_full_code_v4.zip"
