from __future__ import annotations

import pandas as pd

from omie.extractors.base import LogFn


def process_departments(df: pd.DataFrame, log: LogFn) -> pd.DataFrame:
    log("Processando estrutura hierárquica de departamentos...")
    df = df.copy()
    # API Omie usa estrutura/descricao; o restante do pipeline usa structure/description
    if "structure" not in df.columns and "estrutura" in df.columns:
        df = df.rename(columns={"estrutura": "structure"})
    if "description" not in df.columns and "descricao" in df.columns:
        df = df.rename(columns={"descricao": "description"})
    if "structure" not in df.columns:
        return df

    df["levels"] = df["structure"].astype(str).str.split(".")
    for i in range(4):
        df[f"level_{i + 1}"] = df["levels"].apply(
            lambda x: x[i] if x is not None and len(x) > i else None
        )
    df["depth"] = df["levels"].apply(len)

    for i in range(4):
        df[f"level_desc_{i + 1}"] = None

    for depth in range(4, 0, -1):
        structures = df[df["depth"] >= depth]["structure"].tolist()
        for structure in structures:
            structure_filter = ".".join(str(structure).split(".")[:depth])
            matches = df[df["structure"] == structure_filter]
            if matches.empty or "description" not in matches.columns:
                continue
            description = matches["description"].iloc[0]
            df.loc[df["structure"] == structure, f"level_desc_{depth}"] = description

    df.drop(columns=["levels"], inplace=True)
    return df
