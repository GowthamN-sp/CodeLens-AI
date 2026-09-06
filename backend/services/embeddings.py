from sentence_transformers import SentenceTransformer

from backend.config import EMBEDDING_MODEL_NAME

_model = None


def get_embedding_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _model


def embed_texts(texts: list[str]):
    if not texts:
        return []
    return get_embedding_model().encode(texts, show_progress_bar=False).tolist()
