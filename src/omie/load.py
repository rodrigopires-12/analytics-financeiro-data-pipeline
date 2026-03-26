from __future__ import annotations

import time
from typing import Dict, Optional

import pandas as pd
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from omie.extractors.base import LogFn


def _pg_ident(name: str) -> str:
    """Identificador Postgres com aspas (evita injeção no nome da tabela)."""
    return '"' + name.replace('"', '""') + '"'


def _table_column_names(engine: Engine, table_name: str) -> set[str]:
    insp = inspect(engine)
    return {c["name"] for c in insp.get_columns(table_name)}


# Colunas que as views SQL esperam; se a API não mandar em nenhuma linha, o pandas omite e o Postgres fica sem a coluna.
_CANONICAL_OPTIONAL_COLUMNS: Dict[str, tuple[str, ...]] = {
    "omie_contas_receber": ("recebimento",),
    "omie_contas_pagar": ("pagamento",),
}


def _ensure_canonical_columns(df: pd.DataFrame, table_name: str) -> pd.DataFrame:
    missing = [
        c
        for c in _CANONICAL_OPTIONAL_COLUMNS.get(table_name, ())
        if c not in df.columns
    ]
    if not missing:
        return df
    out = df.copy()
    for c in missing:
        out[c] = None
    return out


def save_to_db(
    engine: Engine,
    df: pd.DataFrame,
    table_name: str,
    log: LogFn,
    rename: Optional[Dict[str, str]] = None,
) -> None:
    start = time.time()
    if df.empty:
        log(f"Nenhum dado para salvar em '{table_name}'")
        return

    if rename:
        df = df.rename(columns=rename)

    df = _ensure_canonical_columns(df, table_name)

    # Evitar DROP em todo sync: TRUNCATE + append preserva views.
    # Se o DataFrame tiver colunas diferentes da tabela (ex.: description vs descricao),
    # é preciso recriar: DROP … CASCADE remove views dependentes — rode apply_views de novo.
    insp = inspect(engine)
    exists = insp.has_table(table_name)
    q = _pg_ident(table_name)
    df_cols = set(map(str, df.columns))
    schema_drift = (
        exists and _table_column_names(engine, table_name) != df_cols
    )
    if schema_drift:
        log(
            f"Schema de '{table_name}' diverge do DataFrame; recriando tabela (CASCADE). "
            "Execute de novo: python scripts/apply_views.py"
        )

    with engine.begin() as conn:
        if exists and schema_drift:
            conn.execute(text(f"DROP TABLE {q} CASCADE"))
            exists = False
        if exists:
            conn.execute(text(f"TRUNCATE TABLE {q}"))
        df.to_sql(
            table_name,
            conn,
            if_exists="append" if exists else "replace",
            index=False,
        )
    log(f"{len(df)} registros salvos em '{table_name}' ({time.time() - start:.2f}s)")
