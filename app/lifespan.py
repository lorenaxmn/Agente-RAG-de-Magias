"""Gancho para Lifespan: startup/shutdown da aplicação."""

from contextlib import asynccontextmanager

from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: conectar DB, carregar cache, etc.
    app.state.started_at = None  # gancho: timestamp ou métricas
    yield
    # Shutdown: fechar conexões, limpar recursos
