import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import Failure
from app.database.chroma_store import clear
from app.ingestion.ingest import ingest

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--rebuild", action="store_true")
    group.add_argument("--clear", action="store_true")
    args = parser.parse_args()
    try:
        if args.clear:
            clear()
            print("Cleared handbook collection.")
        else:
            print(json.dumps(ingest(args.rebuild), indent=2))
    except Failure as e:
        sys.exit(str(e))
