import logging
from pydantic_settings import BaseSettings

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    # Server
    debug: bool = True
    log_level: str = "DEBUG"

    # MariaDB (QNAP NAS)
    db_host: str = "localhost"
    db_port: int = 3306
    db_name: str = "dungeoncodex"
    db_user: str = "dungeoncodex"
    db_pass: str = ""

    # SQLite cache (local volume)
    cache_db_path: str = "./cache.db"

    # Ollama
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "phi3:mini"

    # Admin
    admin_key: str = "changeme"

    # Sessions
    session_expiry_days: int = 365

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

logger.debug(
    "Config loaded | debug=%s log_level=%s db_host=%s db_name=%s ollama_host=%s",
    settings.debug,
    settings.log_level,
    settings.db_host,
    settings.db_name,
    settings.ollama_host,
)
