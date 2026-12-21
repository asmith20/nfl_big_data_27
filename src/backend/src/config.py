from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

ENV_FILE = Path(__file__).resolve().parent / ".env"


class Settings(BaseSettings):
    # Resolved relative to this file so it loads regardless of the working directory.
    # Real environment variables take precedence over values in .env.
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore")

    database_name: str
    database_host: str = "localhost"
    database_port: int = 5432
    database_user: str = "postgres"
    database_password: SecretStr

    @property
    def database_url(self) -> URL:
        # URL.create escapes special characters in the password.
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.database_user,
            password=self.database_password.get_secret_value(),
            host=self.database_host,
            port=self.database_port,
            database=self.database_name,
        )


settings = Settings()
