#!/bin/zsh
set -eu
cd "${0:A:h}"
if [[ ! -x .venv/bin/python ]]; then
    echo 'Follow README.md to install the Python 3.12 environment first.'
    exit 1
fi
[[ -f .env ]] || cp .env.example .env
.venv/bin/python scripts/ingest_pdf.py
.venv/bin/python scripts/configure.py
exec .venv/bin/python run.py
