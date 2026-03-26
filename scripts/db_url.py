"""URL do Postgres a partir do .env (compartilhado entre scripts)."""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def build_database_url() -> str:
    load_dotenv(repo_root() / ".env")
    explicit = os.getenv("DATABASE_URL")
    if explicit:
        return explicit

    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    name = os.getenv("DB_NAME")
    if not all([user, password is not None, name]):
        raise SystemExit(
            "Defina DATABASE_URL ou DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME no .env"
        )
    user_q = quote_plus(user)
    pass_q = quote_plus(password)
    return f"postgresql+psycopg2://{user_q}:{pass_q}@{host}:{port}/{name}"
