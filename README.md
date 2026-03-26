# Analytics financeiro

## Extração Omie

Instalação (recomendado, ambiente virtual):

```bash
pip install -e .
```

Sincronização (usa variáveis de `.env`; ver [.env.example](.env.example)):

```bash
python scripts/run_omie_sync.py --mode full    # CR, CP, clientes, departamentos, NFSe
python scripts/run_omie_sync.py --mode partial # só departamentos (carga rápida)
```

Ou, com `PYTHONPATH=src`, use `from omie.sync import OmieClient`.

**Importante:** não use um arquivo chamado `omie.py` na raiz — ele substitui o pacote `omie`. Para script legado na raiz, use [omie_compat.py](omie_compat.py): `from omie_compat import OmieClient`.

Catálogo da fonte (contas a receber): [docs/catalogo/omie/listar_contas_receber.yaml](docs/catalogo/omie/listar_contas_receber.yaml).

Views para Metabase (Postgres): [sql/README.md](sql/README.md). Aplicar com `python scripts/apply_views.py` (não exige `psql` no host).
