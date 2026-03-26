from __future__ import annotations

import numpy as np
import pandas as pd

from omie.extractors.base import LogFn


def _base_valor_documento(df: pd.DataFrame) -> pd.Series | None:
    if "document_value" in df.columns:
        return df["document_value"]
    if "valor_documento" in df.columns:
        return df["valor_documento"]
    return None


def process_accounts_receivable(df: pd.DataFrame, log: LogFn) -> pd.DataFrame:
    log("Processando estrutura de contas a receber...")
    if "distribution" not in df.columns and "distribuicao" in df.columns:
        df = df.rename(columns={"distribuicao": "distribution"})

    if "distribution" not in df.columns:
        df = df.copy()
        df["department_code"] = None
        df["department_percentage"] = 100.0
        base = _base_valor_documento(df)
        df["vl_linha"] = (
            pd.to_numeric(base, errors="coerce")
            if base is not None
            else np.nan
        )
        if "project_code" not in df.columns:
            df["project_code"] = None
        return df

    df = df.explode("distribution", ignore_index=True)
    df["department_code"] = df["distribution"].apply(
        lambda x: x.get("cCodDep") if isinstance(x, dict) else 0
    )
    df["department_percentage"] = df["distribution"].apply(
        lambda x: x.get("nPerDep") if isinstance(x, dict) else 100
    )

    base = _base_valor_documento(df)
    if base is not None:
        pct = pd.to_numeric(df["department_percentage"], errors="coerce").fillna(100.0)
        df["vl_linha"] = pd.to_numeric(base, errors="coerce") * pct / 100.0
    else:
        df["vl_linha"] = np.nan

    df.drop(columns=["distribution"], inplace=True)
    if "project_code" not in df.columns:
        df["project_code"] = None

    return df
