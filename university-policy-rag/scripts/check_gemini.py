"""Verify the configured model without transmitting any document content."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import config as c
from app.core.generator import client

if __name__ == "__main__":
    try:
        client(c.MODEL)
    except c.Failure as exc:
        sys.exit(str(exc))
    print(
        f"Model lookup succeeded for {c.MODEL}. Verify free quota in AI Studio before use."
    )
