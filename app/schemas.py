from pydantic import BaseModel
from typing import Any, Dict, List, Optional


class ErrorDetail(BaseModel):
    """Schema para respostas de erro (gancho próxima etapa)."""

    detail: str
    code: str | None = None


class EchoIn(BaseModel):
    message: str
    tags: List[str] = []


class EchoOut(BaseModel):
    message: str
    length: int


class QueryRequest(BaseModel):
    question: str
    session_id: Optional[str] = None


class Source(BaseModel):
    title: Optional[str] = None
    url: Optional[str] = None
    metadata: Dict[str, Any] | None = None


class QueryResponse(BaseModel):
    answer: str
    sources: List[Source] = []
