-- Grão: linha de título a pagar (sem rateio de departamento no pipeline hoje — vl_linha = valor do título)
-- Baixa: coluna pagamento como JSON em texto. Chaves Omie: data, valor, desconto, juros, multa.
CREATE OR REPLACE VIEW fato_contas_pagar AS
SELECT p.empresa_codigo,
    p.empresa_nome,
    p.codigo_lancamento_omie,
    p.codigo_lancamento_integracao,
    p.codigo_cliente_fornecedor,
    to_date(
        NULLIF(trim(p.data_vencimento), ''),
        'DD/MM/YYYY'
    ) AS dt_vencimento,
    to_date(NULLIF(trim(p.data_previsao), ''), 'DD/MM/YYYY') AS dt_previsao,
    to_date(NULLIF(trim(p.data_emissao), ''), 'DD/MM/YYYY') AS dt_emissao,
    --   to_date(NULLIF(trim(p.data_registro), ''), 'DD/MM/YYYY') AS dt_registro,
    to_date(
        NULLIF(trim(px.pg->>'data'), ''),
        'DD/MM/YYYY'
    ) AS dt_pagamento,
    p.valor_documento::double precision AS vl_documento_titulo,
    p.valor_documento::double precision AS vl_linha,
    NULLIF(trim(px.pg->>'valor'), '')::double precision AS vl_pagamento,
    NULLIF(trim(px.pg->>'desconto'), '')::double precision AS vl_pagamento_desconto,
    NULLIF(trim(px.pg->>'juros'), '')::double precision AS vl_pagamento_juros,
    NULLIF(trim(px.pg->>'multa'), '')::double precision AS vl_pagamento_multa,
    p.codigo_categoria,
    p.status_titulo,
    p.numero_documento,
    p.numero_parcela,
    p.numero_documento_fiscal -- p.numero_pedido,
    --   p.chave_nfe,
    --   p.codigo_vendedor,
    --   p.observacao
FROM omie_contas_pagar p
    CROSS JOIN LATERAL (
        SELECT CASE
                WHEN p.pagamento IS NOT NULL
                AND btrim(p.pagamento::text) ~ '^\{' THEN p.pagamento::jsonb
                ELSE NULL::jsonb
            END AS pg
    ) px;