import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
PDF = ROOT / os.getenv("PDF_PATH", "data/mirai_academic_and_hostel_handbook_50p.pdf")
DB = ROOT / os.getenv("CHROMA_PATH", "chroma_db")
NAME = os.getenv("COLLECTION_NAME", "mirai_handbook")
SIZE = int(os.getenv("CHUNK_SIZE", "800"))
OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
TOP_K = int(os.getenv("TOP_K", "5"))
THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.35"))
MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
TIMEOUT = int(os.getenv("GEMINI_TIMEOUT_MS", "30000"))
EMBED = "sentence-transformers/all-MiniLM-L6-v2"
DIM = 384
MISSING = "[not found]"
if not (0 <= OVERLAP < SIZE and TOP_K > 0 and -1 <= THRESHOLD <= 1 and TIMEOUT > 0):
    raise ValueError("Invalid chunk, retrieval or timeout configuration.")


def key():
    return os.getenv("GEMINI_API_KEY", "").strip()


class Failure(Exception):
    def __init__(self, message, status=503):
        super().__init__(message)
        self.status = status


def answer_mode():
    """Pick one provider before retrieval. Never hide a failed Gemini request."""
    choice = os.getenv("ANSWER_MODE", "auto").strip().lower()
    if choice == "auto":
        return "gemini" if key() else "local"
    if choice not in {"local", "gemini"}:
        raise Failure("ANSWER_MODE must be auto, local or gemini.", 500)
    return choice
