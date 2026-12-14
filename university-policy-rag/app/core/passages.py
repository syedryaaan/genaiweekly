"""Reassemble ranked parent pages and map exact evidence spans to chunk IDs."""

from dataclasses import dataclass

from app import config as c


@dataclass
class Page:
    text: str
    spans: list[tuple[int, int, str]]

    def cite(self, *quotes):
        """Greedy interval cover, including text that straddles a chunk boundary."""
        intervals = []
        for quote in quotes:
            start = self.text.find(quote)
            if not quote or start < 0:
                raise c.Failure("Evidence mismatch. Rebuild the index.")
            intervals.append((start, start + len(quote)))
        ids = []
        covered = 0
        for start, end in sorted(intervals):
            start = max(start, covered)
            while start < end:
                start, cid = max((b, cid) for a, b, cid in self.spans if a <= start < b)
                covered = start
                ids.append(cid)
        return ids


def parents(rows):
    by_page = {}
    for row in rows:
        by_page.setdefault(row["page_number"], []).append(row)
    for chunks in by_page.values():
        body = ""
        spans = []
        for chunk in sorted(chunks, key=lambda row: row["chunk_id"]):
            offset = c.OVERLAP if spans else 0
            piece = chunk["text"]
            if offset and body[-offset:] != piece[:offset]:
                raise c.Failure("Inconsistent passage boundaries. Rebuild the index.")
            start = len(body) - offset
            body += piece[offset:]
            spans.append((start, len(body), chunk["chunk_id"]))
        yield Page(body, spans)
