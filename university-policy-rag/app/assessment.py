from app.config import Failure, answer_mode
from app.core.rag_pipeline import answer, evidence
from app.questions import QUESTIONS


def run_assessment():
    results = []
    for q in QUESTIONS:
        evidence.set(())
        entry = {
            "answer_mode": answer_mode(),
            "question": q,
            "answer": None,
            "sources": [],
            "error": None,
        }
        try:
            entry.update(answer(q))
        except Failure as exc:
            entry["error"] = str(exc)
        except Exception:  # noqa: BLE001 - isolate failures without exposing internal paths
            entry["error"] = "Unexpected processing failure. Check local setup."
        entry["retrieved"] = [
            {k: v for k, v in row.items() if k != "text"} for row in evidence.get()
        ]
        results.append(entry)
    return results
