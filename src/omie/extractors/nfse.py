from __future__ import annotations

from typing import Any, List

import pandas as pd

from omie.client import OmieHttpClient
from omie.config import DEFAULT_PAGE_SIZE, Company
from omie.extractors.base import LogFn, fetch_for_all_companies, fetch_paginated


def _dedupe_raw_nfse(rows: List[dict], company: Company, log: LogFn) -> List[dict]:
    """
    A API às vezes repete a mesma nota em páginas diferentes ou no mesmo lote.
    Usa Cabecalho.nCodNF (código interno Omie) por empresa.
    """
    seen: set[tuple[str, Any]] = set()
    out: List[dict] = []
    skipped = 0
    for row in rows:
        key: tuple[str, Any] | None = None
        cab = row.get("Cabecalho")
        if isinstance(cab, dict):
            nid = cab.get("nCodNF")
            if nid is not None and nid != "":
                key = (company.id, nid)
        if key is not None:
            if key in seen:
                skipped += 1
                continue
            seen.add(key)
        out.append(row)
    if skipped:
        log(
            f"[{company.name}] ListarNFSEs: {skipped} registro(s) ignorado(s) "
            "(mesmo Cabecalho.nCodNF)."
        )
    return out


def _fetch_company(
    http: OmieHttpClient,
    company: Company,
    log: LogFn,
    *,
    fixed_param: dict,
    dedupe_by_ncodnf: bool,
) -> List[dict]:
    rows = fetch_paginated(
        http,
        company,
        "servicos/nfse/",
        "ListarNFSEs",
        fixed_param,
        "nfseEncontradas",
        pagination="nPagina",
        page_size=DEFAULT_PAGE_SIZE,
        log=log,
    )
    if dedupe_by_ncodnf:
        return _dedupe_raw_nfse(rows, company, log)
    return rows


def fetch_nfse(
    http: OmieHttpClient, companies: list[Company], log: LogFn
) -> pd.DataFrame:
    # Doc Omie: cExibirDepartamentos=S traz rateio em OrdemServico.Departamentos
    # (cCodigoDepartamento, nPercentualDistribuicao, nValorDistribuicao).
    return fetch_for_all_companies(
        http,
        companies,
        lambda h, c: _fetch_company(
            h,
            c,
            log,
            fixed_param={"cExibirDepartamentos": "S"},
            dedupe_by_ncodnf=True,
        ),
        log,
    )


def fetch_nfse_pure(
    http: OmieHttpClient, companies: list[Company], log: LogFn
) -> pd.DataFrame:
    """
    ListarNFSEs só com paginação (sem cExibirDepartamentos nem outros filtros).
    Não deduplica por nCodNF — útil para comparar com omie_faturamento e achar
    duplicatas vindas da API/paginação vs. pipeline.
    """
    log(
        "NFSe (modo puro): ListarNFSEs sem parâmetros extras além da paginação; "
        "sem dedupe por Cabecalho.nCodNF."
    )
    return fetch_for_all_companies(
        http,
        companies,
        lambda h, c: _fetch_company(
            h,
            c,
            log,
            fixed_param={},
            dedupe_by_ncodnf=False,
        ),
        log,
    )
