from typing import Literal

from pydantic import BaseModel, Field

DocType = Literal["all", "resume", "engineering", "other"]
StoredDocType = Literal["resume", "engineering", "other"]


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    doc_type: DocType = "all"


class Source(BaseModel):
    source: str
    doc_type: StoredDocType
    chunk_index: int | None = None
    distance: float | None = None
    text: str
    citation_index: int


class DocumentInfo(BaseModel):
    source: str
    doc_type: StoredDocType
    chunks: int
    size_bytes: int = 0


class UploadResponse(BaseModel):
    message: str
    source: str
    doc_type: StoredDocType
    new_chunks: int
    total_chunks: int


class EvaluationCase(BaseModel):
    id: str
    question: str
    expected_sources: list[str]
    doc_type: StoredDocType
