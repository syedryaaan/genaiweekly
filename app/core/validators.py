import re

from app import config as c

from . import generator


def quantities(text):
    return {
        re.sub(r"\s+", "", n.lower())
        for n in re.findall(
            r"(?<!\w)(?:₹\s*|rs\.?\s*)?\d+(?:\.\d+)?(?:\s*%|\s+days?|\s+marks?|\s+hours?|\s+months?)?",
            text,
            re.IGNORECASE,
        )
    }


def validate(q, rows, candidate):
    if (
        not candidate
        or candidate == c.MISSING
        or re.search(r"page[_ ]\d|chunk[_ ]\d|https?://", candidate, re.IGNORECASE)
    ):
        return []
    evidence = {r["chunk_id"]: r["text"] for r in rows}
    numbers = quantities(candidate)
    if not numbers <= quantities(" ".join(evidence.values())):
        return []
    verdict = generator.verify(q, rows, candidate)
    if not isinstance(verdict, dict) or verdict.get("supported") is not True:
        return []
    ids = verdict.get("sources")
    if (
        not isinstance(ids, list)
        or not ids
        or not all(isinstance(i, str) and i in evidence for i in ids)
    ):
        return []
    if not numbers <= quantities(" ".join(evidence[i] for i in ids)):
        return []
    return list(dict.fromkeys(ids))
