from pathlib import Path

import pymupdf


def create_demo(path):
    if path.exists():
        raise FileExistsError(path)
    with pymupdf.open() as pdf:
        for text in [
            "The library book loan period is 21 days.",
            "The bicycle parking area is beside the garden.",
            "The arts department manages the pottery studio.",
            "The telescope workshop starts at noon.",
            "The orchestra rehearses on Tuesdays.",
        ]:
            pdf.new_page().insert_text((60, 70), text)
        pdf.save(path)


if __name__ == "__main__":
    create_demo(Path(__file__).resolve().parents[1] / "data" / "handbook.pdf")
