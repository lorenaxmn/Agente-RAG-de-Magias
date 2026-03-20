from fastapi.testclient import TestClient

import app.api as api_module
from app.schemas import QueryResponse
from main import app

client = TestClient(app)


def test_query_faq_scenarios_with_stubbed_agent(monkeypatch):
    async def fake_run_agent(payload):
        question = payload.question.lower()
        if "incantacao" in question:
            answer = "A incantacao e Accio."
        elif "pontos fracos" in question:
            answer = "Accio perde eficiencia com objetos pesados."
        elif "compare" in question:
            answer = "Accio convoca objetos; Alohomora destranca fechaduras."
        elif "nao sabe" in question:
            answer = "Nao tenho contexto para responder com seguranca."
        else:
            answer = "Accio e uma magia de convocacao."
        return QueryResponse(answer=answer, sources=[])

    monkeypatch.setattr(api_module, "run_agent", fake_run_agent)

    scenarios = [
        ("Fale sobre a magia Accio.", "Accio"),
        ("Qual e a incantacao dela?", "incantacao"),
        ("E quais pontos fracos dessa magia?", "eficiencia"),
        ("Compare Accio e Alohomora.", "Alohomora"),
        ("Quando voce deve dizer que nao sabe?", "contexto"),
    ]

    for question, expected in scenarios:
        response = client.post(
            "/v1/query", json={"question": question, "session_id": "s1"}
        )
        assert response.status_code == 200
        assert expected.lower() in response.json()["answer"].lower()


def test_query_email_command_dry_run(monkeypatch):
    from app.services import agent_service as service_module

    class FakeSMTPTool:
        name = "smtp_email"

        def invoke(self, input):
            return {
                "status": "dry_run",
                "to": input["to"],
                "subject": input["subject"],
                "message": "Dry run ativo: email nao foi enviado.",
            }

    monkeypatch.setattr(
        service_module.agent_service._factory,
        "get_tool",
        lambda tool_name: FakeSMTPTool() if tool_name == "smtp_email" else None,
    )

    response = client.post(
        "/v1/query",
        json={
            "question": "/email aluna@exemplo.com|Resumo|Entrega concluida",
            "session_id": "automation-1",
        },
    )
    assert response.status_code == 200
    assert "[Email] status=dry_run" in response.json()["answer"]


def test_query_email_help():
    response = client.post(
        "/v1/query",
        json={"question": "/email help", "session_id": "automation-2"},
    )
    assert response.status_code == 200
    assert "Use: /email" in response.json()["answer"]


def test_query_returns_http_502_when_agent_fails(monkeypatch):
    async def failing_run_agent(payload):
        raise api_module.AgentExecutionError("falha simulada")

    monkeypatch.setattr(api_module, "run_agent", failing_run_agent)

    response = client.post(
        "/v1/query",
        json={"question": "teste erro", "session_id": "err-1"},
    )
    assert response.status_code == 502
    assert response.json()["detail"] == "Falha ao processar a consulta do agente."
