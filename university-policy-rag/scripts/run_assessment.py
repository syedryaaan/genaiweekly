import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.assessment import run_assessment
from app.config import ROOT, answer_mode

if __name__ == "__main__":
    print("Answer mode:", answer_mode())
    results = run_assessment()
    for i, row in enumerate(results, 1):
        print(f"Q{i}", row["question"])
        print("Error:" if row["error"] else "Answer:", row["error"] or row["answer"])
        print("Sources:", row["sources"], "Retrieved:", row["retrieved"])
    (ROOT / "assessment_results.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8"
    )
    sys.exit(int(any(r["error"] for r in results)))
