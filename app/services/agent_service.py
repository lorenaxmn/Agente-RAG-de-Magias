import logging
import time
from typing import Any

from fastapi.concurrency import run_in_threadpool

from app.schemas import QueryRequest, QueryResponse, Source
from app.services.agent_factory import AgentFactory


class AgentExecutionError(Exception):
    """Erro previsível de execução do agente para camada de API tratar."""


class AgentService:
    """Orquestra o ciclo de pergunta/resposta do agente na API."""

    def __init__(self, factory: AgentFactory | None = None) -> None:
        self._factory = factory or AgentFactory()
        self._log = logging.getLogger("app")

    @staticmethod
    def _parse_email_command(question: str) -> dict[str, str] | None:
        """
        Interpreta comandos no formato:
        /email destinatario@dominio.com|Assunto|Mensagem
        """
        text = question.strip()
        if not text.startswith("/email "):
            return None
        payload = text.removeprefix("/email ").strip()
        if payload.lower() == "help":
            return {"help": "1"}
        parts = [part.strip() for part in payload.split("|", 2)]
        if len(parts) != 3:
            return {"error": "Formato inválido."}
        return {"to": parts[0], "subject": parts[1], "body": parts[2]}

    async def run(self, query: QueryRequest) -> QueryResponse:
        """
        Executa o agente e adapta o resultado bruto para o contrato da API.

        Mantém tolerância a falhas para não derrubar o endpoint em erro de upstream.
        """

        email_payload = self._parse_email_command(query.question)
        if email_payload is not None:
            if "help" in email_payload:
                return QueryResponse(
                    answer=(
                        "Use: /email destinatario@dominio.com|Assunto|Mensagem. "
                        "Exemplo: /email aluna@exemplo.com|Resumo|Entrega concluida."
                    ),
                    sources=[],
                )
            if "error" in email_payload:
                return QueryResponse(
                    answer=(
                        "Formato inválido para email. "
                        "Use /email destinatario|Assunto|Mensagem"
                    ),
                    sources=[],
                )

            smtp_tool = self._factory.get_tool("smtp_email")
            if smtp_tool is None:
                return QueryResponse(
                    answer="Tool de email não está disponível no momento.",
                    sources=[],
                )

            started = time.perf_counter()
            try:
                self._log.info(
                    "tool_call_start tool=smtp_email to=%s", email_payload["to"]
                )
                tool_result = await run_in_threadpool(smtp_tool.invoke, email_payload)
                elapsed_ms = (time.perf_counter() - started) * 1000
                self._log.info(
                    "tool_call_done tool=smtp_email status=%s dur_ms=%.1f",
                    tool_result.get("status", "unknown"),
                    elapsed_ms,
                )
                return QueryResponse(
                    answer=(
                        f"[Email] status={tool_result.get('status')} "
                        f"destino={tool_result.get('to')} "
                        f"obs={tool_result.get('message')}"
                    ),
                    sources=[],
                )
            except Exception:
                elapsed_ms = (time.perf_counter() - started) * 1000
                self._log.exception(
                    "tool_call_failed tool=smtp_email dur_ms=%.1f", elapsed_ms
                )
                return QueryResponse(
                    answer=(
                        "Não consegui executar o envio de email agora. "
                        "Verifique formato e credenciais SMTP."
                    ),
                    sources=[],
                )

        started = time.perf_counter()

        def _call_agent() -> dict[str, Any]:
            return self._factory.invoke(
                question=query.question,
                session_id=query.session_id,
            )

        try:
            raw = await run_in_threadpool(_call_agent)
        except Exception:
            elapsed_ms = (time.perf_counter() - started) * 1000
            self._log.exception(
                "agent_execution_failed session_id=%s dur_ms=%.1f",
                query.session_id,
                elapsed_ms,
            )
            raise AgentExecutionError("Falha na execução do agente.")
        elapsed_ms = (time.perf_counter() - started) * 1000
        self._log.info(
            "agent_execution_ok session_id=%s dur_ms=%.1f",
            query.session_id,
            elapsed_ms,
        )

        answer = raw.get("answer") or raw.get("final_answer") or "Sem resposta."
        raw_sources = raw.get("sources") or raw.get("retrieved_docs") or []
        sources: list[Source] = []
        seen_keys: set[tuple[str | None, str | None]] = set()

        for source in raw_sources:
            if hasattr(source, "metadata"):
                metadata = dict(source.metadata or {})
                title = (
                    metadata.get("nome")
                    or metadata.get("title")
                    or metadata.get("source")
                    or "Fonte"
                )
                url = metadata.get("url")
            elif isinstance(source, dict):
                metadata = source.get("metadata") or {}
                title = (
                    source.get("title")
                    or metadata.get("nome")
                    or metadata.get("title")
                    or metadata.get("source")
                    or "Fonte"
                )
                url = source.get("url")
            else:
                metadata = {}
                title = "Fonte"
                url = None

            key = (title, url)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            sources.append(Source(title=title, url=url, metadata=metadata))

        return QueryResponse(answer=answer, sources=sources)


agent_service = AgentService()


async def run_agent(query: QueryRequest) -> QueryResponse:
    """Função de fachada para manter compatibilidade com o router atual."""
    return await agent_service.run(query)
