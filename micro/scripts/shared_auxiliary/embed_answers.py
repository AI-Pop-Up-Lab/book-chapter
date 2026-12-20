"""Identical embedding settings for notebooks 03 and 05."""
import os

import numpy as np
from openai import OpenAI


def embed_answers(texts):
    """Send each interview as a separate input, even when batching requests."""
    texts = list(texts)
    if not texts or any(not text.strip() for text in texts):
        raise ValueError("Expected one nonempty answer per interview.")

    embedding_client = OpenAI(
        api_key=os.getenv("AZURE_EMBEDDINGS_API_KEY") or os.environ["AZURE_OPENAI_API_KEY"],
        base_url=os.environ["AZURE_OPENAI_BASE_URL"].rstrip("/") + "/",
    )

    batch_size = 32
    vectors = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start:start + batch_size]
        response = embedding_client.embeddings.create(model="embed-v-4-0", input=batch)

        # Reassemble the batch in input order before linking vectors to survey rows.
        ordered = sorted(response.data, key=lambda item: item.index)
        if [item.index for item in ordered] != list(range(len(batch))):
            raise ValueError(f"Unexpected embedding indices in batch starting at {start}")
        vectors.extend(item.embedding for item in ordered)

    embeddings = np.asarray(vectors, dtype=np.float32)
    if embeddings.ndim != 2 or not np.isfinite(embeddings).all() or not embeddings.any(axis=1).all():
        raise ValueError("Expected finite, nonzero embedding vectors.")
    return embeddings
