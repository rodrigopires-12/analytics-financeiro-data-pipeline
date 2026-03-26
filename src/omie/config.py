from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

BASE_URL = "https://app.omie.com.br/api/v1/"
DEFAULT_PAGE_SIZE = 1000
DEPARTMENTS_PAGE_SIZE = 50
REQUEST_TIMEOUT = 30
MAX_RETRIES = 5


@dataclass(frozen=True)
class Company:
    """Empresa configurada no Omie (credenciais + identificador analítico)."""

    id: str
    name: str
    app_key: str | None
    app_secret: str | None


def load_companies() -> list[Company]:
    load_dotenv()
    return [
        Company(
            id="pa",
            name="PA Latinoamericana",
            app_key=os.getenv("OMIE_APP_KEY_PA"),
            app_secret=os.getenv("OMIE_APP_SECRET_PA"),
        ),
        Company(
            id="12",
            name="12 Transformacao Digital LTDA",
            app_key=os.getenv("OMIE_APP_KEY_12"),
            app_secret=os.getenv("OMIE_APP_SECRET_12"),
        ),
    ]


def companies_with_credentials(companies: list[Company]) -> list[Company]:
    out: list[Company] = []
    for c in companies:
        if c.app_key and c.app_secret:
            out.append(c)
    return out
