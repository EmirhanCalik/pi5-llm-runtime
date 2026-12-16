#!/usr/bin/env bash
# Fast local checks (same as CI static jobs): ruff, pytest, shellcheck if installed.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
python -m ruff check .
python -m pytest tests/ -q
if command -v shellcheck >/dev/null 2>&1; then
    shopt -s globstar nullglob
    files=(**/*.sh)
    [ ${#files[@]} -gt 0 ] && shellcheck "${files[@]}"
else
    echo "shellcheck not installed: skipped (CI runs it)"
fi
