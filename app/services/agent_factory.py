import os
from typing import Any
from uuid import uuid4

from dotenv import load_dotenv
from langchain_aws import ChatBedrock
from langchain_aws.embeddings.bedrock import BedrockEmbeddings
from langchain_core.chat_history import (
    BaseChatMessageHistory,
    InMemoryChatMessageHistory,
)
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnablePassthrough
from langchain_core.runnables.history import RunnableWithMessageHistory

from app.data.protocols import RetrieverProvider, ToolLike
from app.data.vector_store import PGVectorRetrieverProvider
from app.settings import get_settings
from app.services.tools.smtp_tool import SMTPEmailTool

load_dotenv()
settings = get_settings()
aws_region = os.environ.get("AWS_DEFAULT_REGION", settings.aws_region)


class AgentFactory:
    """Factory para montar cadeia RAG com memória de curto prazo."""

    def __init__(
        self,
        retriever_provider: RetrieverProvider | None = None,
        tools: list[ToolLike] | None = None,
    ) -> None:
        self._embedding_service = BedrockEmbeddings(
            model_id=settings.bedrock_embedding_model_id,
            region_name=aws_region,
            aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"),
        )
        self._retriever_provider = retriever_provider or PGVectorRetrieverProvider(
            embedding_service=self._embedding_service,
            retriever_k=settings.retriever_k,
        )
        default_tools: list[ToolLike] = [
            SMTPEmailTool(
                smtp_host=settings.smtp_host,
                smtp_port=settings.smtp_port,
                smtp_user=settings.smtp_user,
                smtp_password=settings.smtp_password,
                sender_email=settings.smtp_sender_email,
                use_tls=settings.smtp_use_tls,
                dry_run=settings.smtp_dry_run,
            )
        ]
        active_tools = tools if tools is not None else default_tools
        self._tools = {tool.name: tool for tool in active_tools}
        self._chat_history_store: dict[str, BaseChatMessageHistory] = {}
        self._chain = None

    def _get_session_history(self, session_id: str) -> BaseChatMessageHistory:
        if (
            session_id not in self._chat_history_store
            and len(self._chat_history_store) >= settings.memory_max_sessions
        ):
            oldest_session_id = next(iter(self._chat_history_store))
            self._chat_history_store.pop(oldest_session_id, None)
        if session_id not in self._chat_history_store:
            self._chat_history_store[session_id] = InMemoryChatMessageHistory()
        return self._chat_history_store[session_id]

    @staticmethod
    def _format_docs(docs: list[Document]) -> str:
        parts: list[str] = []
        for index, doc in enumerate(docs, 1):
            name = doc.metadata.get("nome", "N/A") if doc.metadata else "N/A"
            parts.append(f"[{index}] Magia: {name}\n{doc.page_content}")
        return "\n\n---\n\n".join(parts)

    def build(self):
        """Monta e memoiza a cadeia principal do agente."""
        if self._chain is not None:
            return self._chain

        retriever = self._retriever_provider.get_retriever()
        llm = ChatBedrock(
            model_id=settings.bedrock_model_id,
            region_name=aws_region,
            aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"),
            model_kwargs={
                "temperature": settings.llm_temperature,
                "max_tokens": settings.llm_max_tokens,
            },
        )

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "Você é um assistente sobre magias de Harry Potter. Regras:\n"
                    "1. Use APENAS as informações do contexto abaixo para responder.\n"
                    "2. Sempre que citar uma magia, use o nome dela "
                    "(ex.: Accio, Imperius).\n"
                    "3. Seja direto e completo; se o contexto tiver a resposta, "
                    "responda com base nele.\n"
                    "4. Só diga que não sabe se não houver informação "
                    "relacionada no contexto.\n"
                    "5. Fora de escopo, diga: "
                    "'Não tenho contexto para responder com segurança.'\n"
                    "6. Se houver fontes, cite os nomes das magias usadas.\n\n"
                    "Contexto:\n{context}",
                ),
                MessagesPlaceholder(variable_name="history"),
                ("human", "{input}"),
            ]
        )
        combine_docs_chain = prompt | llm | StrOutputParser()

        rag_chain = RunnablePassthrough.assign(
            context=lambda payload: retriever.invoke(payload["input"])
        ).assign(
            answer=lambda payload: combine_docs_chain.invoke(
                {
                    "context": self._format_docs(payload["context"]),
                    "input": payload["input"],
                    "history": payload.get("history", []),
                }
            )
        )

        self._chain = RunnableWithMessageHistory(
            rag_chain,
            get_session_history=self._get_session_history,
            input_messages_key="input",
            history_messages_key="history",
            output_messages_key="answer",
        )
        return self._chain

    def invoke(self, question: str, session_id: str | None = None) -> dict[str, Any]:
        """Executa uma pergunta no agente com memória por sessão."""
        chain = self.build()
        safe_session_id = session_id or f"ephemeral-{uuid4()}"
        return chain.invoke(
            {"input": question},
            config={"configurable": {"session_id": safe_session_id}},
        )

    def get_tool(self, tool_name: str) -> ToolLike | None:
        """Recupera uma tool registrada na factory pelo nome."""
        return self._tools.get(tool_name)
