#!/usr/bin/env python3
"""
Diagnóstico NFSe: chama ListarNFSEs com filtros (número + contrato) e mostra
onde o pipeline multiplica linhas.

Uso (na raiz do repo, com .env das chaves Omie):

  PYTHONPATH=src python scripts/debug_nfse_case.py
  PYTHONPATH=src python scripts/debug_nfse_case.py --ncod-nf 10412166824 --empresa pa
  PYTHONPATH=src python scripts/debug_nfse_case.py --empresa pa --verbose-expand

Omie: o que parece "número da nota" na tela costuma ser nNumeroNFSe; o valor grande
tipo 10412166824 em geral é nCodNF (código interno). Use --ncod-nf para esse caso.

Se não achar nota, o script tenta filtros alternativos.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_scripts = Path(__file__).resolve().parent
_repo = _scripts.parent
if str(_repo / "src") not in sys.path:
    sys.path.insert(0, str(_repo / "src"))

from dotenv import load_dotenv

load_dotenv(_repo / ".env")


def _summarize_row(row: dict[str, Any]) -> None:
    cab = row.get("Cabecalho")
    if isinstance(cab, dict):
        print(
            "    Cabecalho: nCodNF=%r nNumeroNFSe=%r cSerieNFSe=%r cStatusNFSe=%r"
            % (
                cab.get("nCodNF"),
                cab.get("nNumeroNFSe"),
                cab.get("cSerieNFSe"),
                cab.get("cStatusNFSe"),
            )
        )
    os_ = row.get("OrdemServico")
    if isinstance(os_, dict):
        depts = os_.get("Departamentos")
        cats = os_.get("Categorias")
        print(
            "  OrdemServico: nCodigoOS=%r cNumeroContrato=%r Departamentos tipo=%s len=%s Categorias tipo=%s len=%s"
            % (
                os_.get("nCodigoOS"),
                os_.get("cNumeroContrato"),
                type(depts).__name__,
                len(depts) if isinstance(depts, list) else "n/a",
                type(cats).__name__,
                len(cats) if isinstance(cats, list) else "n/a",
            )
        )


def _inventory_lists(df: Any) -> None:
    import pandas as pd

    if df.empty:
        return
    for col in df.columns:
        v = df[col].iloc[0]
        if isinstance(v, list):
            print(f"  [lista] {col!r} — len(amostra)={len(v)}")
        if isinstance(v, dict):
            keys = list(v.keys())
            print(f"  [dict]  {col!r} — keys({len(keys)})={keys[:15]}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Debug NFSe filtrada (Omie → pipeline).")
    parser.add_argument(
        "--numero-nfse",
        default=None,
        help="nNumeroNFSe na API (número exibido na NFS-e, ex.: 9402)",
    )
    parser.add_argument(
        "--ncod-nf",
        type=int,
        default=None,
        help="nCodNF na API (código interno Omie do cabeçalho, ex.: 10412166824)",
    )
    parser.add_argument("--contrato", default="2026/00007", help="cNumeroContrato na API")
    parser.add_argument("--empresa", default=None, help="Filtrar por id (ex.: pa, 12)")
    parser.add_argument(
        "--verbose-expand",
        action="store_true",
        help="Log de cada explode/normalize em expand_nested_columns",
    )
    parser.add_argument(
        "--dump-raw",
        action="store_true",
        help="Grava JSON bruto do primeiro lote em debug_nfse_raw.json",
    )
    args = parser.parse_args()

    # Caso típico deste repo: "número" grande = nCodNF (não confundir com nNumeroNFSe).
    if args.ncod_nf is None and args.numero_nfse is None:
        args.ncod_nf = 10412166824

    import pandas as pd

    from omie.client import OmieHttpClient
    from omie.config import companies_with_credentials, load_companies
    from omie.transform.common import (
        convert_lists_and_dicts_to_json,
        expand_nested_columns,
    )
    from omie.transform.nfse import drop_redundant_line_item_columns

    def log(msg: str) -> None:
        print(msg)

    http = OmieHttpClient(log=lambda _: None)

    companies = companies_with_credentials(load_companies())
    if args.empresa:
        companies = [c for c in companies if c.id == args.empresa]
    if not companies:
        raise SystemExit("Nenhuma empresa com credenciais no .env (ou --empresa inválido).")

    filter_variants: list[dict[str, Any]] = []

    base = {"cExibirDepartamentos": "S", "nPagina": 1, "nRegPorPagina": 50}

    if args.ncod_nf is not None:
        filter_variants.append({**base, "nCodNF": args.ncod_nf})
    if args.numero_nfse:
        filter_variants.append(
            {**base, "nNumeroNFSe": str(args.numero_nfse), "cNumeroContrato": str(args.contrato)}
        )
        filter_variants.append({**base, "nNumeroNFSe": str(args.numero_nfse)})
    if args.contrato:
        filter_variants.append({**base, "cNumeroContrato": str(args.contrato)})

    if not filter_variants:
        raise SystemExit("Informe ao menos um filtro (--ncod-nf, --numero-nfse ou --contrato).")

    all_rows: list[dict[str, Any]] = []
    used_filter: dict[str, Any] | None = None

    for company in companies:
        print(f"\n{'=' * 60}\nEmpresa: {company.name} ({company.id})\n{'=' * 60}")
        data = None
        for fv in filter_variants:
            payload = {
                "call": "ListarNFSEs",
                "app_key": company.app_key,
                "app_secret": company.app_secret,
                "param": [fv],
            }
            print(f"\nRequisição param: {json.dumps(fv, ensure_ascii=False)}")
            data = http.request_json("servicos/nfse/", payload)
            if not data:
                print("  (sem resposta JSON)")
                continue
            batch = data.get("nfseEncontradas") or []
            print(
                f"  nTotRegistros={data.get('nTotRegistros')!r} "
                f"nTotPaginas={data.get('nTotPaginas')!r} "
                f"len(lote)={len(batch)}"
            )
            if batch:
                used_filter = fv
                if args.dump_raw:
                    out_path = _repo / "debug_nfse_raw.json"
                    out_path.write_text(
                        json.dumps(data, ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )
                    print(f"  JSON salvo em {out_path}")
                for row in batch:
                    if isinstance(row, dict):
                        row = {**row, "empresa_codigo": company.id, "empresa_nome": company.name}
                        all_rows.append(row)
                break
            print("  (lote vazio, tentando filtro mais largo...)")

    if not all_rows:
        raise SystemExit(
            "\nNenhuma NF encontrada com os filtros. Confira número/contrato na Omie "
            "ou use outra empresa (--empresa)."
        )

    print(f"\nFiltro que retornou dados: {json.dumps(used_filter, ensure_ascii=False)}")
    print(f"Registros brutos (linhas API): {len(all_rows)}")
    for i, row in enumerate(all_rows[:3]):
        print(f"\n--- Registro bruto #{i} ---")
        _summarize_row(row)

    df = pd.DataFrame(all_rows)
    print(f"\n>>> DataFrame inicial: {len(df)} linha(s), {len(df.columns)} colunas")
    _inventory_lists(df)

    d0 = df.copy()
    d1 = drop_redundant_line_item_columns(d0.copy(), log)
    print(f"\n>>> Após drop_redundant_line_item_columns: {len(d1)} linha(s)")

    print("\n>>> Expand SEM preservar OrdemServico (cartesiano Dept×Categoria se ambos listas):")
    bad = expand_nested_columns(
        d1.copy(),
        log,
        log_expand_steps=args.verbose_expand,
    )
    print(f"    linhas finais: {len(bad)}")

    print("\n>>> Expand COM OrdemServico preservado (igual ao pipeline sync):")
    good = expand_nested_columns(
        d1.copy(),
        log,
        extra_preserve=frozenset({"OrdemServico"}),
        log_expand_steps=args.verbose_expand,
    )
    print(f"    linhas finais: {len(good)}")

    good2 = convert_lists_and_dicts_to_json(good.copy(), log)
    deduped = good2.drop_duplicates().reset_index(drop=True)
    print(f"\n>>> Após JSON + drop_duplicates(): {len(deduped)} linha(s)")

    if len(bad) > len(good):
        print(
            f"\n[OK] OrdemServico explodido multiplicava linhas: "
            f"{len(bad)} → {len(good)} (preservar OrdemServico no pipeline corrige isso)."
        )


if __name__ == "__main__":
    main()
