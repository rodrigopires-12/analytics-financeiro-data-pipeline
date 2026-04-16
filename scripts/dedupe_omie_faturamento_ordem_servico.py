#!/usr/bin/env python3
"""
Remove linhas duplicadas em omie_faturamento com o mesmo JSON de OrdemServico.

Por padrão só mostra o que seria apagado (dry-run). Use --execute para aplicar.

  PYTHONPATH=src python scripts/dedupe_omie_faturamento_ordem_servico.py
  PYTHONPATH=src python scripts/dedupe_omie_faturamento_ordem_servico.py --execute
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_scripts = Path(__file__).resolve().parent
if str(_scripts) not in sys.path:
    sys.path.insert(0, str(_scripts))

from db_url import build_database_url, repo_root  # noqa: E402

from dotenv import load_dotenv  # noqa: E402

load_dotenv(repo_root() / ".env")


def _pg_quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _find_ordem_servico_column(names: list[str]) -> str | None:
    for c in names:
        if c.lower() == "ordemservico":
            return c
    return None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Deduplica omie_faturamento por igualdade do campo OrdemServico (JSON)."
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Apaga de fato as linhas extras. Sem isso, apenas relatório.",
    )
    parser.add_argument(
        "--partition",
        choices=("text", "jsonb"),
        default="text",
        help="Como comparar: text (string exata após trim) ou jsonb (igualdade semântica; falha se JSON inválido).",
    )
    parser.add_argument(
        "--table",
        default="omie_faturamento",
        help="Nome da tabela (default: omie_faturamento).",
    )
    args = parser.parse_args()

    from sqlalchemy import create_engine, inspect, text

    engine = create_engine(build_database_url())
    insp = inspect(engine)
    if not insp.has_table(args.table):
        raise SystemExit(f"Tabela '{args.table}' não existe.")

    col_names = [c["name"] for c in insp.get_columns(args.table)]
    os_col = _find_ordem_servico_column(col_names)
    if not os_col:
        raise SystemExit(
            f"Coluna OrdemServico não encontrada em {args.table}. Colunas: {col_names}"
        )

    q_tbl = _pg_quote_ident(args.table)
    q_col = _pg_quote_ident(os_col)

    if args.partition == "jsonb":
        part_key = f"{q_col}::jsonb"
        where_non_empty = f"{q_col} IS NOT NULL AND trim({q_col}::text) <> ''"
    else:
        part_key = f"trim({q_col}::text)"
        where_non_empty = f"{q_col} IS NOT NULL AND trim({q_col}::text) <> ''"

    # Linhas a manter: rn = 1; apagar rn > 1
    inner = f"""
    SELECT ctid,
           row_number() OVER (PARTITION BY {part_key} ORDER BY ctid) AS rn
    FROM {q_tbl}
    WHERE {where_non_empty}
    """

    count_sql = text(
        f"""
    SELECT count(*)::bigint
    FROM ({inner}) ranked
    WHERE rn > 1
    """
    )

    delete_sql = text(
        f"""
    DELETE FROM {q_tbl} o
    WHERE o.ctid IN (
      SELECT ctid FROM ({inner}) ranked WHERE rn > 1
    )
    """
    )

    preview_sql = text(
        f"""
    SELECT {part_key} AS partition_key,
           count(*)::bigint AS linhas,
           count(*)::bigint - 1 AS extras
    FROM {q_tbl}
    WHERE {where_non_empty}
    GROUP BY 1
    HAVING count(*) > 1
    ORDER BY extras DESC
    LIMIT 30
    """
    )

    with engine.connect() as conn:
        n_delete = conn.execute(count_sql).scalar_one()
        print(f"Tabela: {args.table} | coluna: {os_col!r} | partição: {args.partition}")
        print(f"Linhas duplicadas a remover (extras): {n_delete}")

        if n_delete and args.partition == "text":
            rows = conn.execute(preview_sql).fetchall()
            if rows:
                print("\nAmostra de grupos duplicados (até 30, chave truncada):")
                for pk, total, extras in rows:
                    pk_s = (str(pk)[:120] + "…") if pk and len(str(pk)) > 120 else str(pk)
                    print(f"  {extras} extra(s) em grupo ({total} linhas) — {pk_s!r}")

        if not args.execute:
            print("\nDry-run: nada foi apagado. Rode com --execute para aplicar.")
            return

        if n_delete == 0:
            print("Nada a fazer.")
            return

        # SQLAlchemy 2: connect() já está em transação; não aninhar conn.begin().
        result = conn.execute(delete_sql)
        conn.commit()
        print(
            f"DELETE concluído (linhas afetadas conforme driver: {result.rowcount})."
        )

        n_after = conn.execute(count_sql).scalar_one()
        if n_after:
            print(f"Aviso: ainda restam {n_after} linhas marcadas como extra (rever filtro).")
        else:
            print("Nenhuma duplicata restante por esse critério.")


if __name__ == "__main__":
    main()
