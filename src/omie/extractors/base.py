from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Literal, Optional

import pandas as pd

from omie.client import OmieHttpClient
from omie.config import Company

LogFn = Callable[[str], None]

PaginationStyle = Literal["pagina", "nPagina"]


def fetch_paginated(
    http: OmieHttpClient,
    company: Company,
    endpoint: str,
    call: str,
    fixed_param: Dict[str, Any],
    result_key: str,
    *,
    pagination: PaginationStyle = "pagina",
    page_size: int,
    log: LogFn,
) -> List[dict]:
    """
    Percorre páginas até lote vazio ou até total_de_paginas/nTotPaginas (Omie).

    Não para quando len(lote) < registros_por_pagina pedido: a API costuma limitar
    (ex.: 100/página) e isso encerraria na primeira página por engano.

    Acrescenta empresa_codigo e empresa_nome em cada registro.
    """
    page = 1
    all_rows: List[dict] = []

    while True:
        if pagination == "pagina":
            param_dict = {
                **fixed_param,
                "pagina": page,
                "registros_por_pagina": page_size,
            }
        else:
            param_dict = {
                **fixed_param,
                "nPagina": page,
                "nRegPorPagina": page_size,
            }

        payload = {
            "call": call,
            "app_key": company.app_key,
            "app_secret": company.app_secret,
            "param": [param_dict],
        }

        log(f"[{company.name}] {call} página {page} ({endpoint})")
        data: Optional[Dict[str, Any]] = http.request_json(endpoint, payload)
        if data is None:
            log(f"[{company.name}] Falha na página {page}; interrompendo paginação.")
            break

        batch = data.get(result_key) or []
        if not isinstance(batch, list):
            log(f"[{company.name}] Resposta sem lista em '{result_key}'; interrompendo.")
            break

        for row in batch:
            if isinstance(row, dict):
                row["empresa_codigo"] = company.id
                row["empresa_nome"] = company.name
                all_rows.append(row)

        log(f"[{company.name}] {len(batch)} registros na página {page}")

        if len(batch) == 0:
            break

        total_pages = data.get("total_de_paginas")
        if total_pages is None:
            total_pages = data.get("nTotPaginas")
        if total_pages is not None:
            try:
                if page >= int(total_pages):
                    break
            except (TypeError, ValueError):
                pass

        page += 1

    return all_rows


def fetch_for_all_companies(
    http: OmieHttpClient,
    companies: list[Company],
    fetch_one: Callable[[OmieHttpClient, Company], List[dict]],
    log: LogFn,
) -> pd.DataFrame:
    rows: List[dict] = []
    for company in companies:
        log(f"Iniciando coleta para empresa: {company.name}")
        t0 = time.time()
        rows.extend(fetch_one(http, company))
        log(f"Coleta finalizada para {company.name} em {time.time() - t0:.2f}s")
    log(f"Total geral coletado: {len(rows)} registros.")
    return pd.DataFrame(rows)
