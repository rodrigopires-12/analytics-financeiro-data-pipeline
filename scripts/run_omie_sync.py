#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sqlalchemy import create_engine

_scripts = Path(__file__).resolve().parent
if str(_scripts) not in sys.path:
    sys.path.insert(0, str(_scripts))

from db_url import build_database_url, repo_root


def _ensure_src_on_path() -> None:
    src = repo_root() / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))


def main() -> None:
    _ensure_src_on_path()
    from omie.sync import OmieClient

    parser = argparse.ArgumentParser(description="Sincroniza dados Omie → banco.")
    parser.add_argument(
        "--mode",
        choices=("full", "partial", "faturamento_teste"),
        default="full",
        help="'full': CR, CP, clientes, departamentos, NFSe. 'partial': só departamentos. "
        "'faturamento_teste': NFSe puras (sem cExibirDepartamentos) → omie_faturamento_teste.",
    )
    args = parser.parse_args()

    engine = create_engine(build_database_url())
    OmieClient(engine).update(args.mode)


if __name__ == "__main__":
    main()
