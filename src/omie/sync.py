from __future__ import annotations

import time
from sqlalchemy.engine import Engine

from dotenv import load_dotenv

from omie.client import OmieHttpClient
from omie.config import companies_with_credentials, load_companies
from omie.extractors.clientes import fetch_clientes
from omie.extractors.contas_pagar import fetch_contas_pagar
from omie.extractors.contas_receber import fetch_contas_receber
from omie.extractors.departamentos import fetch_departamentos
from omie.extractors.nfse import fetch_nfse, fetch_nfse_pure
from omie.load import save_to_db
from omie.transform.pipeline import process_data

_NFSE_RENAME = {
    "nNF": "numero_nf",
    "dEmi": "data_emissao",
    "dPrev": "data_prevista",
    "vDesc": "valor_desconto",
    "vNF": "valor_total",
}


class OmieClient:
    """Orquestra extração (API), transformação e carga no banco."""

    def __init__(self, db_engine: Engine) -> None:
        load_dotenv()
        self._engine = db_engine
        all_companies = load_companies()
        self._companies = companies_with_credentials(all_companies)
        self._http = OmieHttpClient(log=self._log)
        configured_ids = {c.id for c in self._companies}
        for c in all_companies:
            if c.id not in configured_ids:
                self._log(
                    f"Aviso: credenciais ausentes para '{c.name}' ({c.id}); empresa ignorada."
                )

    @staticmethod
    def _log(msg: str) -> None:
        timestamp = time.strftime("[%Y-%m-%d %H:%M:%S]")
        print(f"{timestamp} {msg}")

    def fetch_and_save_invoices_to_db(self) -> None:
        print("Updating invoices...")
        df = fetch_nfse(self._http, self._companies, self._log)
        df = process_data(df, self._log, record_type="nfse")
        save_to_db(self._engine, df, "omie_faturamento", self._log, rename=_NFSE_RENAME)

    def fetch_and_save_invoices_pure_test_to_db(self) -> None:
        """Grava NFSe cruas (sem cExibirDepartamentos) em omie_faturamento_teste."""
        print("Updating invoices (pure NFSe → omie_faturamento_teste)...")
        df = fetch_nfse_pure(self._http, self._companies, self._log)
        df = process_data(df, self._log, record_type="nfse_pure")
        save_to_db(
            self._engine, df, "omie_faturamento_teste", self._log, rename=_NFSE_RENAME
        )

    def fetch_and_save_accounts_receivable_to_db(self) -> None:
        print("Updating accounts receivable...")
        df = fetch_contas_receber(self._http, self._companies, self._log)
        df = process_data(df, self._log, record_type="accounts_receivable")
        save_to_db(self._engine, df, "omie_contas_receber", self._log)

    def fetch_and_save_accounts_payable_to_db(self) -> None:
        print("Updating accounts payable...")
        df = fetch_contas_pagar(self._http, self._companies, self._log)
        df = process_data(df, self._log)
        save_to_db(self._engine, df, "omie_contas_pagar", self._log)

    def fetch_and_save_clients_to_db(self) -> None:
        print("Updating clients...")
        df = fetch_clientes(self._http, self._companies, self._log)
        df = process_data(df, self._log)
        save_to_db(self._engine, df, "omie_clientes", self._log)

    def fetch_and_save_departments_to_db(self) -> None:
        print("Updating departments...")
        df = fetch_departamentos(self._http, self._companies, self._log)
        df = process_data(df, self._log, record_type="departments")
        save_to_db(self._engine, df, "omie_departamentos", self._log)

    def update(self, mode: str) -> None:
        self._log(f"Iniciando atualização Omie ({mode})...")
        start_time = time.time()
        try:
            if mode == "full":
                self.fetch_and_save_accounts_receivable_to_db()
                self.fetch_and_save_accounts_payable_to_db()
                self.fetch_and_save_clients_to_db()
                self.fetch_and_save_departments_to_db()
                self.fetch_and_save_invoices_to_db()
            elif mode == "faturamento_teste":
                self.fetch_and_save_invoices_pure_test_to_db()
            elif mode == "partial":
                self.fetch_and_save_departments_to_db()
            else:
                self._log(
                    "Modo inválido. Use 'full', 'partial' ou 'faturamento_teste'."
                )
                return
            self._log(f"Atualização concluída em {time.time() - start_time:.2f}s")
        except Exception as e:
            self._log(f"Erro durante atualização: {e}")
