from __future__ import annotations

import html
import json

import pandas as pd

from omie.extractors.base import LogFn

# Blocos de baixa Omie: não achatar — viram JSON em texto para as views SQL lerem com ::jsonb
_PRESERVE_NESTED = frozenset({"recebimento", "pagamento"})


def _cell_to_dict_for_normalize(x: object) -> dict:
    """Garante dict para json_normalize; escalares viram chave única (evita 'found float')."""
    if isinstance(x, dict):
        return x
    if x is None:
        return {}
    try:
        if pd.isna(x):
            return {}
    except (TypeError, ValueError):
        pass
    return {"__scalar__": x}


def expand_nested_columns(
    df: pd.DataFrame,
    log: LogFn,
    *,
    extra_preserve: frozenset[str] | None = None,
    log_expand_steps: bool = False,
) -> pd.DataFrame:
    preserve = _PRESERVE_NESTED | (extra_preserve or frozenset())
    log("Expandindo colunas aninhadas (dicts/lists)...")
    step = 0
    while True:
        nested_cols = [
            col
            for col in df.columns
            if col not in preserve
            and df[col].apply(lambda x: isinstance(x, (list, dict))).any()
        ]
        if not nested_cols:
            break
        if log_expand_steps:
            log(f"  expand ciclo {step}: colunas={nested_cols!r}, linhas={len(df)}")
        step += 1
        for col in nested_cols:
            if df[col].apply(lambda x: isinstance(x, list)).any():
                df = df.explode(col, ignore_index=True)
                if log_expand_steps:
                    log(f"    após explode({col!r}): {len(df)} linhas")
            if col in df.columns and df[col].apply(
                lambda x: isinstance(x, dict)
            ).any():
                # API Omie às vezes mistura dict e número na mesma coluna; json_normalize exige dicts.
                normalized = df[col].map(_cell_to_dict_for_normalize)
                expanded = pd.json_normalize(normalized).add_prefix(f"{col}_")
                df = pd.concat([df.drop(columns=[col]), expanded], axis=1)
                if log_expand_steps:
                    log(f"    após normalize({col!r}): {len(df)} linhas, cols={len(df.columns)}")
    return df


def unescape_html_entities(df: pd.DataFrame, log: LogFn) -> pd.DataFrame:
    """Omie às vezes envia &amp;, &lt;, etc. em strings (e dentro de dict/list)."""

    def u(x: object) -> object:
        if isinstance(x, str):
            return html.unescape(x)
        if isinstance(x, dict):
            return {k: u(v) for k, v in x.items()}
        if isinstance(x, list):
            return [u(v) for v in x]
        return x

    log("Decodificando entidades HTML em texto (ex.: &amp; → &)...")
    out = df.copy()
    for col in out.columns:
        out[col] = out[col].apply(u)
    return out


def convert_lists_and_dicts_to_json(df: pd.DataFrame, log: LogFn) -> pd.DataFrame:
    log("Convertendo colunas com listas/dicionários em texto JSON...")
    for col in df.columns:
        if df[col].apply(lambda x: isinstance(x, (list, dict))).any():
            df[col] = df[col].apply(
                lambda x: (
                    json.dumps(x, ensure_ascii=False)
                    if isinstance(x, (list, dict))
                    else x
                )
            )
    return df
