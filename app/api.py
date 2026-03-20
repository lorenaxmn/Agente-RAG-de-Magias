import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.agent import run_agent
from app.factory import get_echo_service
from app.schemas import EchoIn, EchoOut, QueryRequest, QueryResponse
from app.services.agent_service import AgentExecutionError

router = APIRouter()
log = logging.getLogger("app")

DB = {1: {"name": "Nimbus 2000"}}


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/items/{item_id}")
def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}


@router.post("/echo", response_model=EchoOut)
def echo(payload: EchoIn, kind: str | None = None):
    # kind="upper" → UpperEcho (gancho para evolução)
    service = get_echo_service(kind=kind)
    return service.echo(payload)


@router.post("/query", response_model=QueryResponse)
async def query(payload: QueryRequest):
    """
    Endpoint principal da API:
    - Rota: POST /v1/query
    - Request: {"question": "...", "session_id": "...?"}
    - Response: {"answer": "...", "sources": [...]}
    """
    log.info(
        "query_received question=%r session_id=%s",
        payload.question,
        payload.session_id,
    )
    try:
        result = await run_agent(payload)
    except AgentExecutionError as exc:
        raise HTTPException(
            status_code=502,
            detail="Falha ao processar a consulta do agente.",
        ) from exc
    log.info(
        "query_answered session_id=%s answer_len=%d sources=%d",
        payload.session_id,
        len(result.answer),
        len(result.sources),
    )
    return result


@router.get("/brooms/{item_id}")
def read_broom(item_id: int):
    if item_id < 1 or item_id not in DB:
        raise HTTPException(status_code=404, detail="Item not found")
    return DB[item_id]


# Gancho próxima etapa: streaming
async def _stream_generator():
    for i in range(5):
        yield f"data: {i}\n\n"


@router.get("/stream")
async def stream():
    return StreamingResponse(
        _stream_generator(),
        media_type="text/event-stream",
    )
