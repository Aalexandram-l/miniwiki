"""Настройки приложения. Все значения только из переменных окружения."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_path: str
    secret_key: str
    admin_username: str
    admin_password: str
    cookie_secure: bool = False


def _required(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Переменная окружения {name} обязательна")
    return value


def load_settings() -> Settings:
    return Settings(
        database_path=os.environ.get("DATABASE_PATH", "./data/miniwiki.db"),
        secret_key=_required("SECRET_KEY"),
        admin_username=_required("ADMIN_USERNAME"),
        admin_password=_required("ADMIN_PASSWORD"),
        cookie_secure=os.environ.get("COOKIE_SECURE", "0") == "1",
    )
