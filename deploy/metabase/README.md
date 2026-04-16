# Metabase (OSS) em Docker

Stack com **Postgres só para o Metabase** (metadados). O **Postgres dos dados** (tabelas `omie_*` e views) continua onde já está; você conecta na interface do Metabase.

## Subir

```bash
cd deploy/metabase
cp .env.example .env
# edite .env e defina MB_DB_PASS

docker compose up -d
```

Abra **http://localhost:3000** (ou a porta em `MB_PORT`). No primeiro acesso, crie o usuário admin.

## Conectar o banco de analytics (Omie / views)

1. **Admin** (ícone de engrenagem) → **Databases** → **Add database** → **PostgreSQL**.
2. Preencha conforme onde roda o Postgres **dos dados**:
   - **Metabase no Docker, Postgres no Mac/Windows (host):** host `host.docker.internal`, porta `5432` (ou a que você expôs), database/usuário/senha do `.env` do projeto.
   - **Metabase e Postgres no mesmo Docker:** use o nome do serviço/rede Docker e porta interna, ou suba o Postgres de dados num `docker-compose` na mesma rede e aponte o hostname do serviço.
   - **Linux:** `host.docker.internal` às vezes não existe; no `docker-compose.yml` do Metabase há comentário com `extra_hosts: host-gateway`, ou use o IP da máquina.
3. Crie um usuário no Postgres **somente leitura** para o Metabase (recomendado).

Use **Sync database schema** depois de mudar views ou tabelas.

## Produção / HTTPS

- Coloque um reverse proxy (Traefik, Caddy, nginx) na frente com TLS.
- Fixe a imagem `metabase/metabase:TAG` em vez de `latest` no `docker-compose.yml`.
- Faça backup do volume `metabase_db_data` (dump do Postgres interno ou snapshot do volume).

## Parar

```bash
docker compose down
```

Dados do Metabase permanecem no volume até `docker compose down -v`.
