from functools import lru_cache

import numpy as np

from app import config as c


@lru_cache(maxsize=1)
def model():
    from sentence_transformers import SentenceTransformer

    try:
        return SentenceTransformer(c.EMBED, device="cpu", local_files_only=True)
    except OSError:
        return SentenceTransformer(c.EMBED, device="cpu")


def encode(texts):
    try:
        vectors = model().encode(
            texts, normalize_embeddings=True, show_progress_bar=False
        )
        if vectors.shape != (len(texts), c.DIM) or not np.allclose(
            np.linalg.norm(vectors, axis=1), 1, atol=1e-4
        ):
            raise ValueError
        return vectors.tolist()
    except Exception:  # noqa: BLE001 - isolate failures without exposing internal paths
        raise c.Failure(
            "Cannot encode text. Check local MiniLM weights, dimensions and download access."
        ) from None
