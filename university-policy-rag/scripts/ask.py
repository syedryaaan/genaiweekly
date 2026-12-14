"""Interactive terminal client using the same pipeline as FastAPI, without a port."""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import config as c
from app.core.rag_pipeline import answer, evidence
from app.ingestion.ingest import ingest


def ask(text, show_context):
    result = answer(text)
    print(result["answer"])
    rows = {row["chunk_id"]: row for row in evidence.get()}
    for cid in result["sources"]:
        r = rows[cid]
        print(f"  Page {r['page_number']} · {cid}")
        if show_context:
            print(r["text"].strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?")
    parser.add_argument(
        "--mode",
        choices=["local", "gemini"],
        help="Override ANSWER_MODE for this session",
    )
    parser.add_argument(
        "--context", action="store_true", help="Include the original source material"
    )
    args = parser.parse_args()
    if args.mode:
        os.environ["ANSWER_MODE"] = args.mode
    info = ingest()
    print(
        f"Mirai Handbook   /   {info['pages']} pages   /   {info['answer_mode']} answers",
        file=sys.stderr,
    )
    if args.question is not None:
        ask(args.question, args.context)
        return
    print("Ask a question. Type /sources to toggle excerpts, or /quit to finish.")
    while True:
        q = input("\nYou  › ").strip()
        if q in {"/quit", "/exit"}:
            return
        if q == "/sources":
            args.context = not args.context
            print("Excerpts on" if args.context else "Excerpts off")
        elif q:
            try:
                ask(q, args.context)
            except c.Failure as exc:
                print(str(exc), file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
    except c.Failure as exc:
        sys.exit(str(exc))
