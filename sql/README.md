# Views para o Metabase (camada analítica)

Pré-requisito: tabelas `omie_*` já criadas pelo pipeline Python. Rode **`python scripts/run_omie_sync.py --mode full`** pelo menos uma vez (o `full` inclui `omie_departamentos`, necessário para `dim_departamento`).

Se o pipeline **recriar** uma tabela Omie (colunas do JSON mudaram), o carregamento pode fazer `DROP TABLE … CASCADE` e **remover views** que dependem dela. Nesse caso rode de novo **`python scripts/apply_views.py`**.

## Aplicar no Postgres

**Recomendado (Python, sem `psql` — conecta na porta exposta do Postgres no host):**

```bash
python scripts/apply_views.py
```

`DATABASE_URL` ou `DB_*` vêm do `.env` (igual ao sync Omie). O banco precisa ser alcançável da máquina onde o Python roda (ex.: `DB_HOST=localhost` se o Docker publica a porta 5432).

Listar o que seria executado:

```bash
python scripts/apply_views.py --dry-run
```

**Alternativa com `psql` local:**

```bash
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/views/00_all.sql
```

Ou, com variáveis do `.env`:

```bash
set -a && source .env && set +a
export DATABASE_URL="${DATABASE_URL:-postgresql://$DB_USER:$DB_PASSWORD@$DB_HOST:$DB_PORT/$DB_NAME}"
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/views/00_all.sql
```

## Departamentos (`dim_departamento`)

O pipeline renomeia `estrutura` → `structure` e `descricao` → `description` antes de gerar `level_*` e `depth`. Se você criou `omie_departamentos` com uma versão antiga do código (só `estrutura` no banco), rode de novo o sync (`full` ou `partial`) para recarregar a tabela; a view espera `structure`, `description`, `depth`, `level_1`…

## Ajustes de schema

A API Omie usa nomes em `snake_case` na documentação atual (`valor_documento`, `codigo_lancamento_omie`, …). A listagem nem sempre traz todos os campos (ex.: `codigo_cliente_fornecedor_integracao` pode não existir na tabela staging).

`fato_contas_receber` / `fato_contas_pagar` esperam as colunas **`recebimento`** e **`pagamento`** como **JSON em texto**. O pipeline não achata esses blocos (`expand_nested_columns`) e o `save_to_db` **garante** que essas colunas existam no DataFrame (mesmo que a API não mande em nenhum registro), para a tabela no Postgres não ficar sem elas. Rode o sync de novo antes de `apply_views.py` se a tabela antiga ainda não tiver essas colunas (o load recria a tabela em caso de *schema drift*).

Se o `apply_views` falhar em **column does not exist**, confira com `\d omie_contas_receber` (ou equivalente) e **remova ou renomeie** a linha correspondente no `CREATE VIEW`, ou acrescente o campo no pipeline se a API passar a devolvê-lo.

Se alguma coluna não existir na sua tabela (por exemplo `recebimento_data` não veio do `json_normalize`), use:

```sql
SELECT column_name FROM information_schema.columns
WHERE table_name = 'omie_contas_receber' ORDER BY 1;
```

Edite o `CREATE VIEW` correspondente ou peça para alinhar o pipeline.

## Conteúdo

| Arquivo | View |
|---------|------|
| `01_dim_cliente.sql` | `dim_cliente` |
| `02_dim_departamento.sql` | `dim_departamento` |
| `03_fato_contas_receber.sql` | `fato_contas_receber` |
| `04_fato_contas_pagar.sql` | `fato_contas_pagar` |
| `05_fato_nfse.sql` | `fato_nfse` |
| `06_mart_receita_realizado.sql` | `mart_receita_realizado` |
| `07_mart_faturamento_nfse.sql` | `mart_faturamento_nfse` |

Recomendação no Metabase: priorizar **marts** para dashboards; fatos/dims para self-service e joins explícitos.
