from __future__ import annotations

import json
from typing import Any

import pandas as pd

from omie.extractors.base import LogFn


def _norm_ordem_servico_key(val: Any) -> str | None:
    if val is None:
        return None
    try:
        if pd.isna(val):
            return None
    except (TypeError, ValueError):
        pass
    s = str(val).strip()
    return s if s else None


def dedupe_by_ordem_servico(df: pd.DataFrame, log: LogFn) -> pd.DataFrame:
    """
    Mantém uma linha por grupo com o mesmo OrdemServico (texto JSON após trim),
    alinhado ao script dedupe_omie_faturamento_ordem_servico.py (modo text).
    Linhas sem OrdemServico não entram na partição.
    """
    if df.empty:
        return df
    col = next((c for c in df.columns if c.lower() == "ordemservico"), None)
    if not col:
        log("Deduplicação OrdemServico: coluna ausente; ignorando.")
        return df
    before = len(df)
    keys = df[col].map(_norm_ordem_servico_key)
    with_os = keys.notna()
    without = df.loc[~with_os].reset_index(drop=True)
    with_df = df.loc[with_os].copy()
    with_df["_dedupe_os"] = keys.loc[with_os].values
    with_df = with_df.drop_duplicates(subset=["_dedupe_os"], keep="first").drop(
        columns=["_dedupe_os"]
    )
    out = pd.concat([without, with_df], ignore_index=True)
    removed = before - len(out)
    if removed:
        log(
            f"Deduplicação por OrdemServico: removida(s) {removed} linha(s) duplicada(s)."
        )
    return out


def _col_has_list(df: pd.DataFrame, name: str) -> bool:
    if name not in df.columns:
        return False
    return bool(df[name].apply(lambda x: isinstance(x, list)).any())


def drop_redundant_line_item_columns(df: pd.DataFrame, log: LogFn) -> pd.DataFrame:
    """
    A API Omie pode enviar Servicos e ListaServicos no mesmo registro.

    - Se **ambos** forem listas: remove ListaServicos (duplicata paralela → cartesiano).
    - Se só ListaServicos for lista e Servicos for dict/resumo: remove Servicos e
      renomeia ListaServicos → Servicos (evita perder itens e evita achatar duas
      fontes diferentes para a mesma linha lógica).
    """
    if df.empty:
        return df
    out = df.copy()
    if "ListaServicos" not in out.columns or "Servicos" not in out.columns:
        return out

    servicos_list = _col_has_list(out, "Servicos")
    lista_list = _col_has_list(out, "ListaServicos")

    if servicos_list and lista_list:
        log(
            "NFSe: removendo ListaServicos (Servicos também é lista; evita cartesiano)."
        )
        out = out.drop(columns=["ListaServicos"])
    elif lista_list and not servicos_list:
        log(
            "NFSe: usando ListaServicos como linhas de serviço (Servicos é objeto único)."
        )
        out = out.drop(columns=["Servicos"])
        out = out.rename(columns={"ListaServicos": "Servicos"})
    return out


def enrich_ordem_servico_flat_columns(df: pd.DataFrame, log: LogFn) -> pd.DataFrame:
    """
    Com OrdemServico preservado (dict), expõe de novo campos usuais para BI/Metabase:
    - colunas do primeiro departamento (mesmo prefixo que o json_normalize gerava);
    - JSON completo da lista de departamentos para rateio multi-departamento no SQL.
    """
    if df.empty or "OrdemServico" not in df.columns:
        return df

    def extras_from_os(os_val: Any) -> dict[str, Any]:
        out_e: dict[str, Any] = {}
        if not isinstance(os_val, dict):
            return out_e

        for k in (
            "nCodigoOS",
            "nNumeroOS",
            "nValorOS",
            "nCodigoContrato",
            "cNumeroContrato",
            "cPedidoCliente",
        ):
            if k in os_val and os_val[k] is not None:
                out_e[f"OrdemServico_{k}"] = os_val[k]

        depts = os_val.get("Departamentos")
        if isinstance(depts, list) and depts:
            out_e["OrdemServico_departamentos_json"] = json.dumps(
                depts, ensure_ascii=False
            )
            d0 = depts[0]
            if isinstance(d0, dict):
                if "cCodigoDepartamento" in d0:
                    out_e["OrdemServico_Departamentos_cCodigoDepartamento"] = d0[
                        "cCodigoDepartamento"
                    ]
                if "nPercentualDistribuicao" in d0:
                    out_e[
                        "OrdemServico_Departamentos_nPercentualDistribuicao"
                    ] = d0["nPercentualDistribuicao"]
                if "nValorDistribuicao" in d0:
                    out_e["OrdemServico_Departamentos_nValorDistribuicao"] = d0[
                        "nValorDistribuicao"
                    ]
                if "nValorFixo" in d0:
                    out_e["OrdemServico_Departamentos_nValorFixo"] = d0["nValorFixo"]

        cats = os_val.get("Categorias")
        if isinstance(cats, list) and cats:
            out_e["OrdemServico_categorias_json"] = json.dumps(
                cats, ensure_ascii=False
            )

        return out_e

    extra_rows = [extras_from_os(v) for v in df["OrdemServico"]]
    extra_df = pd.DataFrame(extra_rows)
    if extra_df.shape[1] == 0:
        return df

    # Não sobrescreve colunas já criadas por outro caminho
    to_add = [c for c in extra_df.columns if c not in df.columns]
    if not to_add:
        return df

    out = pd.concat([df.reset_index(drop=True), extra_df[to_add]], axis=1)
    log(
        f"NFSe: colunas derivadas de OrdemServico: {', '.join(to_add[:6])}"
        + ("…" if len(to_add) > 6 else "")
    )
    return out
