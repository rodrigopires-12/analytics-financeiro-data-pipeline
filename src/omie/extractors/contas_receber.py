from __future__ import annotations

from typing import List

import pandas as pd

from omie.client import OmieHttpClient
from omie.config import DEFAULT_PAGE_SIZE, Company
from omie.extractors.base import LogFn, fetch_for_all_companies, fetch_paginated


def _fetch_company(http: OmieHttpClient, company: Company, log: LogFn) -> List[dict]:
    return fetch_paginated(
        http,
        company,
        "financas/contareceber/",
        "ListarContasReceber",
        {"apenas_importado_api": "N"},
        "conta_receber_cadastro",
        pagination="pagina",
        page_size=DEFAULT_PAGE_SIZE,
        log=log,
    )


def fetch_contas_receber(
    http: OmieHttpClient, companies: list[Company], log: LogFn
) -> pd.DataFrame:
    return fetch_for_all_companies(
        http,
        companies,
        lambda h, c: _fetch_company(h, c, log),
        log,
    )
