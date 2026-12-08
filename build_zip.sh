#!/usr/bin/env bash
# Build ../FTOR-RST.zip from this directory (run from anywhere).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "${ROOT}/.."
rm -f FTOR-RST.zip
zip -r FTOR-RST.zip "$(basename "${ROOT}")" \
  -x "*/preds/*.csv" -x "*/__pycache__/*" -x "*/paper/*.aux" -x "*/paper/*.log" \
  -x "*/paper/main.pdf" -x "*/paper/values.tex" -x "*/.git/*"
echo "Wrote $(pwd)/FTOR-RST.zip"
