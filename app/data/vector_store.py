import asyncio
import os

from langchain_aws.embeddings.bedrock import BedrockEmbeddings
from langchain_postgres import PGEngine, PGVectorStore

from app.data.protocols import RetrieverLike, RetrieverProvider


class PGVectorRetrieverProvider(RetrieverProvider):
    """Encapsula conexão PGVector e entrega um retriever reutilizável."""

    def __init__(
        self,
        embedding_service: BedrockEmbeddings,
        table_name: str = "magias_vectorstore",
        retriever_k: int = 5,
    ) -> None:
        self._embedding_service = embedding_service
        self._table_name = table_name
        self._retriever_k = retriever_k
        self._vector_store: PGVectorStore | None = None
        self._retriever: RetrieverLike | None = None

    async def _build_vector_store(self) -> PGVectorStore:
        host = os.environ.get("POSTGRES_HOST", "127.0.0.1")
        port = int(os.environ.get("POSTGRES_PORT", "5432"))
        user = os.environ.get("POSTGRES_USER", "postgres")
        password = os.environ.get("POSTGRES_PASSWORD", "postgres")
        database = os.environ.get("POSTGRES_DATABASE", "projetolangchain")

        connection_string = (
            f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{database}"
        )
        engine = PGEngine.from_connection_string(url=connection_string)
        return await PGVectorStore.create(
            engine=engine,
            table_name=self._table_name,
            embedding_service=self._embedding_service,
            metadata_columns=[
                "nome",
                "incantacao",
                "criador",
                "origem",
                "efeito",
                "pontosFortes",
                "pontosFracos",
            ],
        )

    def _get_vector_store_sync(self) -> PGVectorStore:
        if self._vector_store is None:
            self._vector_store = asyncio.run(self._build_vector_store())
        return self._vector_store

    def get_retriever(self) -> RetrieverLike:
        if self._retriever is None:
            vector_store = self._get_vector_store_sync()
            self._retriever = vector_store.as_retriever(
                search_kwargs={"k": self._retriever_k}
            )
        return self._retriever
