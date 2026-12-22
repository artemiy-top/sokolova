import hashlib

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str
    secret_key: str = ""
    token_minutes: int = 60 * 24 * 7  # токен живёт неделю

    @model_validator(mode="after")
    def fill_secret_key(self):
        """Шлюз деплоя передаёт только DATABASE_URL, поэтому без SECRET_KEY
        берём стабильный секрет из адреса базы: он содержит пароль БД,
        которого нет у посторонних, и не меняется между перезапусками."""
        if not self.secret_key:
            digest = hashlib.sha256(f"jwt|{self.database_url}".encode())
            self.secret_key = digest.hexdigest()
        return self

    @property
    def async_url(self) -> URL:
        url = make_url(self.database_url)
        if url.drivername not in {"postgres", "postgresql", "postgresql+asyncpg"}:
            raise ValueError("Ожидается адрес PostgreSQL")
        return url.set(drivername="postgresql+asyncpg")


settings = Settings()
