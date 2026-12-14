#!/bin/zsh
set -eu
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then
    echo 'Follow README.md to install Python dependencies first.'
    exit 1
fi
export HF_HUB_OFFLINE=1
exec .venv/bin/python scripts/ask.py --mode local "$@"
