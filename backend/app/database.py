from collections.abc import Iterator
from pathlib import Path

from dotenv import load_dotenv
from pydantic import SecretStr
from pydantic_settings import BaseSettings
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv(Path(__file__).resolve().parents[1] / ".env", interpolate=False)


class DatabaseSettings(BaseSettings):
    database_url: SecretStr
    database_password: SecretStr | None = None


settings = DatabaseSettings()
url = make_url(settings.database_url.get_secret_value())
if settings.database_password:
    # Let SQLAlchemy handle special characters in the password.
    url = url.set(password=settings.database_password.get_secret_value())

engine = create_engine(
    url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
    pool_timeout=5,
    connect_args={"connect_timeout": 5},
    hide_parameters=True,
)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
