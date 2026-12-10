import pytest

from core.config import ConfigError, load_settings

REQUIRED = {
    "POSTGRES_DB": "astas",
    "POSTGRES_USER": "astas",
    "POSTGRES_PASSWORD": "secret",
    "TEDE_OAI_URL": "http://tede.example/oai/request",
}


@pytest.fixture
def env(monkeypatch):
    for name in ("LLM_PROVIDER", "LLM_FALLBACK", "DEEPSEEK_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    for name, value in REQUIRED.items():
        monkeypatch.setenv(name, value)
    return monkeypatch


def test_valid_configuration(env):
    settings = load_settings()
    assert settings.postgres_db == "astas"
    assert settings.database_url().render_as_string(hide_password=True).startswith("postgresql+psycopg://astas:***@")


def test_missing_variable_names_it(env):
    env.delenv("POSTGRES_PASSWORD")
    with pytest.raises(ConfigError) as error:
        load_settings()
    assert "POSTGRES_PASSWORD is missing or empty" in str(error.value)
    assert ".env.example" in str(error.value)


def test_empty_variable_counts_as_missing(env):
    env.setenv("POSTGRES_PASSWORD", "")
    with pytest.raises(ConfigError, match="POSTGRES_PASSWORD is missing or empty"):
        load_settings()


def test_wrong_value_shows_what_was_received(env):
    env.setenv("POSTGRES_PORT", "five")
    with pytest.raises(ConfigError, match=r"POSTGRES_PORT: .*'five'"):
        load_settings()


def test_password_never_printed(env):
    assert "secret" not in repr(load_settings())


def test_provider_without_its_key(env):
    env.setenv("LLM_PROVIDER", "deepseek")
    with pytest.raises(ConfigError, match="LLM_PROVIDER=deepseek needs DEEPSEEK_API_KEY"):
        load_settings()
    env.setenv("LLM_PROVIDER", "ollama")
    env.setenv("LLM_FALLBACK", "openai_compatible")
    with pytest.raises(ConfigError, match="LLM_FALLBACK=openai_compatible needs LLM_API_BASE_URL, LLM_API_KEY"):
        load_settings()


def test_literature_reads_512_tokens_unless_told_otherwise(env):
    env.delenv("LITERATURE_MAX_TOKENS", raising=False)
    assert load_settings().literature_max_tokens == 512
    env.setenv("LITERATURE_MAX_TOKENS", "256")
    assert load_settings().literature_max_tokens == 256
    env.setenv("LITERATURE_MAX_TOKENS", "10")
    with pytest.raises(ConfigError):
        load_settings()
