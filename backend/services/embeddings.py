import httpx
import math
from numbers import Real

from backend.config import (
    EMBEDDING_API_KEY,
    EMBEDDING_DIMENSION,
    EMBEDDING_MODEL_NAME,
    EMBEDDING_PROVIDER,
    FASTEMBED_CACHE_DIR,
    FASTEMBED_THREADS,
    HF_API_TOKEN,
)

_sentence_transformer_model = None
_fastembed_model = None


def get_embedding_model():
    global _sentence_transformer_model
    if _sentence_transformer_model is None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError("Sentence Transformers is not installed.") from exc
        _sentence_transformer_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _sentence_transformer_model


def embed_texts(texts: list[str]):
    if not texts:
        return []
    if EMBEDDING_PROVIDER == "huggingface":
        vectors = _embed_huggingface(texts)
    elif EMBEDDING_PROVIDER == "fastembed":
        try:
            from fastembed import TextEmbedding
        except ImportError as exc:
            raise RuntimeError("FastEmbed is not installed.") from exc
        global _fastembed_model
        if _fastembed_model is None:
            _fastembed_model = TextEmbedding(
                model_name=EMBEDDING_MODEL_NAME,
                cache_dir=FASTEMBED_CACHE_DIR,
                threads=FASTEMBED_THREADS,
            )
        vectors = list(_fastembed_model.embed(texts))
    elif EMBEDDING_PROVIDER == "sentence_transformers":
        vectors = get_embedding_model().encode(texts, show_progress_bar=False)
    else:
        raise RuntimeError(f"Unsupported embedding provider: {EMBEDDING_PROVIDER}")
    return _validate_vectors(vectors, expected_count=len(texts))


def _embed_huggingface(texts: list[str]):
    token = HF_API_TOKEN or EMBEDDING_API_KEY
    if not token:
        raise RuntimeError("Hugging Face embedding provider is missing HF_API_TOKEN.")

    response = httpx.post(
        f"https://router.huggingface.co/hf-inference/models/{EMBEDDING_MODEL_NAME}/pipeline/feature-extraction",
        headers={"Authorization": f"Bearer {token}"},
        json={"inputs": texts},
        timeout=60,
    )
    if response.status_code == 401:
        raise RuntimeError("Hugging Face rejected the embedding API token.")
    if response.status_code == 429:
        raise RuntimeError("Embedding provider rate limit reached. Please retry shortly.")
    if response.status_code >= 400:
        raise RuntimeError("Hosted embedding provider is unavailable.")

    return _validate_vectors(response.json(), expected_count=len(texts), allow_token_vectors=True)


def _as_list(value):
    if hasattr(value, "tolist"):
        return value.tolist()
    return value


def _is_number(value):
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(float(value))


def _validate_vectors(vectors, expected_count: int, allow_token_vectors: bool = False):
    vectors = _as_list(vectors)
    if not isinstance(vectors, (list, tuple)):
        raise RuntimeError("Embedding provider returned an invalid response shape.")
    if expected_count == 1 and len(vectors) == EMBEDDING_DIMENSION and all(_is_number(item) for item in vectors):
        vectors = [vectors]
    if len(vectors) != expected_count or not vectors:
        raise RuntimeError("Embedding provider returned an unexpected batch size.")

    normalized = []
    for vector in vectors:
        vector = _as_list(vector)
        if not isinstance(vector, (list, tuple)) or not vector:
            raise RuntimeError("Embedding provider returned an invalid vector shape.")
        if vector and isinstance(_as_list(vector[0]), (list, tuple)):
            if not allow_token_vectors:
                raise RuntimeError("Embedding provider returned token vectors instead of sentence vectors.")
            token_vectors = [_as_list(token) for token in vector]
            if any(
                not isinstance(token, (list, tuple))
                or len(token) != EMBEDDING_DIMENSION
                or not all(_is_number(value) for value in token)
                for token in token_vectors
            ):
                raise RuntimeError("Embedding provider returned malformed token vectors.")
            vector = [
                sum(float(token[index]) for token in token_vectors) / len(token_vectors)
                for index in range(EMBEDDING_DIMENSION)
            ]
        if len(vector) != EMBEDDING_DIMENSION:
            raise RuntimeError(
                f"Embedding dimension mismatch: expected {EMBEDDING_DIMENSION}, got {len(vector)}."
            )
        if not all(_is_number(value) for value in vector):
            raise RuntimeError("Embedding provider returned non-finite or non-numeric values.")
        normalized.append([float(value) for value in vector])
    return normalized
