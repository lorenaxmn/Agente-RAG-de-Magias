from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Semana 2 - API"
    timeout_ms: int = 8000
    aws_region: str = "us-east-1"
    bedrock_model_id: str = "anthropic.claude-3-5-sonnet-20240620-v1:0"
    bedrock_embedding_model_id: str = "amazon.titan-embed-text-v1"
    retriever_k: int = 3
    memory_max_sessions: int = 200
    llm_temperature: float = 0.2
    llm_max_tokens: int = 500
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_sender_email: str = ""
    smtp_use_tls: bool = True
    smtp_dry_run: bool = True


@lru_cache
def get_settings() -> Settings:
    """Retorna configuração única em cache para toda a aplicação."""
    return Settings()
