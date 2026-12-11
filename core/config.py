from functools import lru_cache
from typing import Literal, Self

from pydantic import Field, SecretStr, ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class ConfigError(Exception):
    pass


class Settings(BaseSettings):
    """Every setting comes from the environment (`.env`); `.env.example` documents each one."""

    model_config = SettingsConfigDict(env_ignore_empty=True, extra="ignore", frozen=True)

    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_db: str
    postgres_user: str
    postgres_password: SecretStr

    admin_setup_token: SecretStr | None = None
    public_origin: str = "http://localhost:8080"

    tede_oai_url: str
    tede_metadata_prefix: str = "xoai"

    log_dir: str = "logs"

    openalex_api_key: SecretStr | None = None
    openalex_route: Literal["gpu", "api"] = "gpu"
    literature_max_tokens: int = Field(default=512, ge=64, le=8192)

    llm_provider: Literal["ollama", "deepseek", "openai_compatible"] = "ollama"
    ollama_url: str = "http://host.docker.internal:11434"
    ollama_model: str = "qwen3:14b"
    deepseek_api_key: SecretStr | None = None
    deepseek_model: str = "deepseek-flash"
    llm_api_base_url: str | None = None
    llm_api_key: SecretStr | None = None
    llm_api_model: str | None = None
    llm_fallback: Literal["none", "deepseek", "openai_compatible"] = "none"

    topic_text: Literal["profile", "abstract", "metadata", "profile_metadata"] = "profile"
    topic_method: Literal["bertopic", "nmf", "lda"] = "bertopic"
    topic_clustering: Literal["kmeans", "hdbscan"] = "kmeans"
    topic_embedding: Literal["e5-instruct", "bge-m3"] = "e5-instruct"

    @model_validator(mode="after")
    def provider_needs_its_keys(self) -> Self:
        needed = {
            "deepseek": ["deepseek_api_key"],
            "openai_compatible": ["llm_api_base_url", "llm_api_key", "llm_api_model"],
        }
        for variable, provider in (("LLM_PROVIDER", self.llm_provider), ("LLM_FALLBACK", self.llm_fallback)):
            missing = [name.upper() for name in needed.get(provider, []) if getattr(self, name) is None]
            if missing:
                raise ValueError(f"{variable}={provider} needs {', '.join(missing)}")
        return self

    def database_url(self, database: str | None = None) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=database or self.postgres_db,
        )


def describe(error: ValidationError) -> str:
    lines = []
    for problem in error.errors():
        name = "_".join(str(part) for part in problem["loc"]).upper()
        if problem["type"] == "missing":
            lines.append(f"- {name} is missing or empty")
        elif name:
            lines.append(f"- {name}: {problem['msg']} (received {problem.get('input')!r})")
        else:
            lines.append(f"- {problem['msg'].removeprefix('Value error, ')}")
    return "Invalid configuration in .env (see .env.example):\n" + "\n".join(lines)


def load_settings(**overrides) -> Settings:
    try:
        return Settings(**overrides)
    except ValidationError as error:
        raise ConfigError(describe(error)) from None


@lru_cache
def get_settings() -> Settings:
    return load_settings()
