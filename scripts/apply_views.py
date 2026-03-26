#!/usr/bin/env python3
"""
Aplica os SQL em sql/views/*.sql no Postgres (ordem 01, 02, …).
Não usa psql — conexão direta com SQLAlchemy (útil quando o cliente só existe no Docker).

Uso (na raiz do repositório):
  python scripts/apply_views.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Permite `from db_url import ...` ao rodar da raiz
_scripts = Path(__file__).resolve().parent
if str(_scripts) not in sys.path:
    sys.path.insert(0, str(_scripts))

from db_url import build_database_url, repo_root
from sqlalchemy import create_engine, text


def main() -> None:
    parser = argparse.ArgumentParser(description="Aplica views SQL no Postgres.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Só lista os arquivos que seriam executados.",
    )
    args = parser.parse_args()

    views_dir = repo_root() / "sql" / "views"
    if not views_dir.is_dir():
        raise SystemExit(f"Pasta não encontrada: {views_dir}")

    files = sorted(
        p
        for p in views_dir.glob("[0-9][0-9]_*.sql")
        if not p.name.startswith("00_")
    )
    if not files:
        raise SystemExit(f"Nenhum sql/views/NN_*.sql (exceto 00_) em {views_dir}")

    if args.dry_run:
        for p in files:
            print(p.relative_to(repo_root()))
        return

    engine = create_engine(build_database_url())
    for path in files:
        sql = path.read_text(encoding="utf-8").strip()
        if not sql:
            continue
        print(f"Aplicando {path.name} …")
        with engine.begin() as conn:
            conn.execute(text(sql))
        print(f"  ok")

    print(f"Concluído: {len(files)} arquivo(s).")


if __name__ == "__main__":
    main()
