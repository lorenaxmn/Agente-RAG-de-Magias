from typing import Any, Protocol

from langchain_core.documents import Document


class RetrieverLike(Protocol):
    """Contrato mínimo para qualquer retriever usado pelo agente."""

    def invoke(self, input: str) -> list[Document]:
        """Retorna documentos relevantes para a pergunta."""


class ToolLike(Protocol):
    """Contrato padrão para tools usadas pelo agente."""

    name: str
    description: str

    def invoke(self, input: Any) -> Any:
        """Executa a tool com payload livre."""


class RetrieverProvider(Protocol):
    """Fornece uma instância de retriever com ciclo de vida encapsulado."""

    def get_retriever(self) -> RetrieverLike:
        """Retorna um retriever pronto para uso."""
