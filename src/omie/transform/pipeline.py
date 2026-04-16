from __future__ import annotations

from typing import Optional

import pandas as pd

from omie.extractors.base import LogFn
from omie.transform.accounts_receivable import process_accounts_receivable
from omie.transform.common import (
    convert_lists_and_dicts_to_json,
    expand_nested_columns,
    unescape_html_entities,
)
from omie.transform.departments import process_departments
from omie.transform.nfse import (
    dedupe_by_ordem_servico,
    drop_redundant_line_item_columns,
    enrich_ordem_servico_flat_columns,
)


def process_data(
    df: pd.DataFrame,
    log: LogFn,
    record_type: Optional[str] = None,
) -> pd.DataFrame:
    import time

    start = time.time()
    log(f"Iniciando processamento de dados ({record_type or 'genérico'})")

    if df.empty:
        log("Nenhum registro para processar.")
        return df

    if record_type == "nfse":
        df = drop_redundant_line_item_columns(df, log)
        # OrdemServico traz Departamentos e Categorias em paralelo; explodir as duas = cartesiano.
        df = expand_nested_columns(
            df,
            log,
            extra_preserve=frozenset({"OrdemServico"}),
        )
        df = enrich_ordem_servico_flat_columns(df, log)
    elif record_type == "nfse_pure":
        # Só serializa JSON para o Postgres; não achata nem deduplica (debug de duplicatas).
        pass
    else:
        df = expand_nested_columns(df, log)

    if record_type == "accounts_receivable":
        df = process_accounts_receivable(df, log)
    elif record_type == "departments":
        df = process_departments(df, log)

    df = unescape_html_entities(df, log)
    df = convert_lists_and_dicts_to_json(df, log)
    if record_type == "nfse":
        df = dedupe_by_ordem_servico(df, log)
    if record_type != "nfse_pure":
        df = df.drop_duplicates().reset_index(drop=True)
    else:
        df = df.reset_index(drop=True)

    log(
        f"Processamento concluído ({len(df)} registros, {time.time() - start:.2f}s)"
    )
    return df
