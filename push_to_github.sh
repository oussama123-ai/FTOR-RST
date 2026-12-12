#!/usr/bin/env bash
# Publish this folder to https://github.com/oussama123-ai/FTOR-RST  (clone -> copy -> commit -> push).
#
#   bash push_to_github.sh ["commit message"]
#
# Works for an empty repository and for one that already holds an earlier release (the history is kept).
# Needs: git, tar, python3, your GitHub login (a personal access token, see docs/PUSH_TO_GITHUB_FR.md).
# Environment: FTOR_REMOTE=<url> pushes somewhere else (tests); DRY_RUN=1 stops before the push.
set -euo pipefail
REMOTE="${FTOR_REMOTE:-https://github.com/oussama123-ai/FTOR-RST.git}"
MSG="${1:-Update FTOR-RST: V4 manuscript, audit tools, figure generator}"
SRC="$(cd "$(dirname "$0")" && pwd)"
need() { command -v "$1" >/dev/null 2>&1 || { echo "ERROR: '$1' is not installed."; exit 1; }; }
need git; need tar
PY=python3; command -v python3 >/dev/null 2>&1 || PY=python; need "$PY"
if [ -z "$(git config --global user.name || true)" ] || [ -z "$(git config --global user.email || true)" ]; then
  echo "ERROR: tell git who you are first:"
  echo "  git config --global user.name  \"Oussama El Othmani\""
  echo "  git config --global user.email \"your-github-email@example.com\""
  exit 1
fi

echo "[1/6] self-tests"
(cd "$SRC" && "$PY" code/ftor_rst.py --selftest >/dev/null && "$PY" code/rigorous_eval.py selftest >/dev/null) \
  || { echo "ERROR: self-tests failed (pip install -r requirements.txt)."; exit 1; }

echo "[2/6] cloning $REMOTE"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
if ! git clone -q "$REMOTE" "$WORK/repo" 2>"$WORK/clone.err"; then
  cat "$WORK/clone.err"
  echo "ERROR: clone failed. Check the URL (create the empty repository on GitHub first), your network and your login."
  exit 1
fi
cd "$WORK/repo"
BRANCH="$(git symbolic-ref --short HEAD 2>/dev/null || echo main)"

echo "[3/6] removing files of earlier releases that no longer exist"
for f in code/fill_values.py code/values_to_tex.py code/run_all.sh paper/values.txt paper/values.tex docs/CHECKLIST.md; do
  if [ -e "$f" ]; then git rm -q "$f"; echo "  removed $f"; fi
done

echo "[4/6] copying the new files (infant-level data, predictions and local builds are never copied)"
(cd "$SRC" && tar -cf - \
  --exclude='./.git' --exclude='__pycache__' --exclude='./submission' \
  --exclude='./preds/*.csv' --exclude='./preds/*/*.csv' --exclude='./figure_data/*.csv' \
  --exclude='./results/_unverified' \
  --exclude='./paper/main.pdf' --exclude='./paper/cover_letter.pdf' --exclude='./paper/mode.tex' --exclude='./paper/pages.tex' \
  --exclude='./paper/*.aux' --exclude='./paper/*.log' --exclude='./paper/*.out' .) | tar -xf -
git add -A
if git ls-files | grep -E '^(preds/.*\.csv|figure_data/.*\.csv|results/_unverified/)'; then
  echo "ERROR: sensitive files are tracked; nothing was pushed."; exit 1
fi

echo "[5/6] changes"
if git diff --cached --quiet; then echo "Nothing to commit: the repository is already up to date."; exit 0; fi
git status --short
git commit -q -m "$MSG"
git log --oneline -1

echo "[6/6] push to $BRANCH"
if [ "${DRY_RUN:-0}" = "1" ]; then echo "DRY_RUN=1: stopped before the push."; exit 0; fi
git push -u origin "$BRANCH"
echo "Done: https://github.com/oussama123-ai/FTOR-RST"
