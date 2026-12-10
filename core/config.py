from functools import lru_cache

from pydantic import SecretStr, ValidationError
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
