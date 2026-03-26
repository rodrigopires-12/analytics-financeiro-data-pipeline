-- Grão: linha analítica de título a receber (após rateio por departamento, quando houver)
-- Baixa: coluna recebimento como JSON em texto (pipeline). Chaves Omie: data, valor, desconto, juros, multa.
CREATE OR REPLACE VIEW fato_contas_receber AS
SELECT r.empresa_codigo,
    r.empresa_nome,
    r.codigo_lancamento_omie,
    r.codigo_lancamento_integracao,
    r.codigo_cliente_fornecedor,
    to_date(
        NULLIF(trim(r.data_vencimento), ''),
        'DD/MM/YYYY'
    ) AS dt_vencimento,
    to_date(NULLIF(trim(r.data_previsao), ''), 'DD/MM/YYYY') AS dt_previsao,
    to_date(NULLIF(trim(r.data_emissao), ''), 'DD/MM/YYYY') AS dt_emissao,
    to_date(NULLIF(trim(r.data_registro), ''), 'DD/MM/YYYY') AS dt_registro,
    to_date(
        NULLIF(trim(rx.rec->>'data'), ''),
        'DD/MM/YYYY'
    ) AS dt_recebimento,
    r.valor_documento::double precision AS vl_documento_titulo,
    r.vl_linha::double precision AS vl_linha,
    NULLIF(trim(rx.rec->>'valor'), '')::double precision AS vl_recebimento,
    NULLIF(trim(rx.rec->>'desconto'), '')::double precision AS vl_recebimento_desconto,
    NULLIF(trim(rx.rec->>'juros'), '')::double precision AS vl_recebimento_juros,
    NULLIF(trim(rx.rec->>'multa'), '')::double precision AS vl_recebimento_multa,
    r.department_code AS codigo_departamento_rateio,
    r.department_percentage AS pct_departamento_rateio,
    r.project_code AS codigo_projeto,
    r.codigo_categoria,
    r.status_titulo,
    r.numero_documento,
    r.numero_parcela,
    r.numero_documento_fiscal,
    r.numero_pedido --   r.chave_nfe,
    -- r.codigo_vendedor,
    -- r.observacao
FROM omie_contas_receber r
    CROSS JOIN LATERAL (
        SELECT CASE
                WHEN r.recebimento IS NOT NULL
                AND btrim(r.recebimento::text) ~ '^\{' THEN r.recebimento::jsonb
                ELSE NULL::jsonb
            END AS rec
    ) rx;