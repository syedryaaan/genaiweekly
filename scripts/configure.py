"""Prompt only in a local interactive terminal. The key never enters argv."""

import getpass
import os
import sys
from pathlib import Path

from dotenv import dotenv_values, set_key

path = Path(__file__).resolve().parents[1] / ".env"
if (
    __name__ == "__main__"
    and sys.stdin.isatty()
    and not (os.getenv("GEMINI_API_KEY") or dotenv_values(path).get("GEMINI_API_KEY"))
):
    print(
        "Gemini sends questions and matching PDF excerpts to Google. Use an eligible free-tier key only."
    )
    value = getpass.getpass(
        "Gemini API key (hidden, press Return for local retrieval only): "
    ).strip()
    if value:
        path.touch(mode=0o600, exist_ok=True)
        path.chmod(0o600)
        set_key(str(path), "GEMINI_API_KEY", value)
