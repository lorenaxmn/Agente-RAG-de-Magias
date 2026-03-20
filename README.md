# Agente RAG de Magias (FastAPI + Bedrock + PGVector)

## Problema que o projeto resolve

Este projeto implementa um **assistente de perguntas e respostas sobre magias de Harry Potter**.
O agente usa RAG para responder com base em conhecimento vetorial (PGVector), evita respostas inventadas e mantém memória curta por `session_id`.

Também inclui uma automação simples com tool SMTP (`/email ...`) para demonstrar uso de tools no mesmo serviço.

## Stack utilizada

- FastAPI
- AWS Bedrock (Claude para geração)
- AWS Bedrock Titan Embeddings
- PostgreSQL + PGVector
- LangChain (orquestração RAG + memória com `RunnableWithMessageHistory`)
- Streamlit (opcional para demo)


## Organização do código (camadas)

- API layer:
  - `app/api.py` (rotas FastAPI com `APIRouter`)
- Service/Core layer:
  - `app/services/agent_service.py`
  - `app/services/agent_factory.py`
  - `app/services/tools/smtp_tool.py`
- Data layer:
  - `app/data/vector_store.py`
  - `app/data/protocols.py`

## Como rodar localmente

1. Criar e ativar ambiente virtual:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

2. Garantir PostgreSQL com extensão PGVector rodando e dados já ingeridos.

3. Criar arquivo `.env` com base em `.env.example`.

4. Subir API:

```bash
uvicorn main:app --reload
```

5. Abrir documentação automática:
- [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## Variáveis `.env` necessárias

Veja `.env.example`. Principais grupos:

- AWS/Bedrock:
  - `AWS_ACCESS_KEY_ID`
  - `AWS_SECRET_ACCESS_KEY`
  - `AWS_SESSION_TOKEN` (quando necessário)
  - `AWS_REGION`
  - `BEDROCK_MODEL_ID`
  - `BEDROCK_EMBEDDING_MODEL_ID`
- Banco vetorial:
  - `POSTGRES_HOST`
  - `POSTGRES_PORT`
  - `POSTGRES_USER`
  - `POSTGRES_PASSWORD`
  - `POSTGRES_DATABASE`
- Ajustes de runtime:
  - `RETRIEVER_K`
  - `LLM_TEMPERATURE`
  - `LLM_MAX_TOKENS`
  - `MEMORY_MAX_SESSIONS`
- SMTP (tool extra):
  - `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_SENDER_EMAIL`
  - `SMTP_USE_TLS`, `SMTP_DRY_RUN`

## Exemplo de uso da API (`POST /v1/query`)

```bash
curl -X POST "http://127.0.0.1:8000/v1/query" ^
  -H "Content-Type: application/json" ^
  -d "{\"question\":\"Fale sobre a magia Accio.\",\"session_id\":\"sessao-demo-1\"}"
```

Resposta esperada:

```json
{
  "answer": "...",
  "sources": [
    {
      "title": "Accio",
      "url": null,
      "metadata": {}
    }
  ]
}
```

## Como a memória conversacional foi implementada

Abordagem escolhida: **LangChain `RunnableWithMessageHistory`**.

- O histórico é armazenado em memória em um dicionário `session_id -> chat_history`.
- A cada chamada de `/v1/query`, o `session_id` define qual histórico será lido/escrito.
- Isso permite manter o contexto por pelo menos 3 turns no mesmo fluxo de conversa.

## Observabilidade e logs

- Middleware HTTP registra rota, método, status e latência.
- Serviço registra início/fim/falha da execução do agente e tools.
- Evidências de interações reais da API estão em `logs/query_interactions.log`.

## Tool extra (SMTP)

No mesmo endpoint `POST /v1/query`:

- Ajuda: `/email help`
- Envio: `/email destinatario@dominio.com|Assunto|Mensagem`

Por padrão, `SMTP_DRY_RUN=true` em desenvolvimento.

