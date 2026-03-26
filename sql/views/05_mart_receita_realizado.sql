-- Receita / CaR com baixa: use dt_recebimento e vl_linha (valor na linha após rateio por departamento)
-- Ajuste o filtro se quiser incluir títulos em aberto com vl_previsto.
CREATE OR REPLACE VIEW mart_receita_realizado AS
SELECT
  f.*,
  c.razao_social AS cliente_razao_social,
  c.cnpj_cpf AS cliente_documento,
  c.nome_fantasia AS cliente_nome_fantasia
FROM fato_contas_receber f
LEFT JOIN dim_cliente c
  ON c.empresa_codigo = f.empresa_codigo
 AND c.codigo_cliente_omie = f.codigo_cliente_fornecedor
WHERE f.dt_recebimento IS NOT NULL;
