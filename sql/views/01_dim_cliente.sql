-- Cadastro de clientes por empresa Omie (chave: empresa + codigo_cliente_omie)
CREATE OR REPLACE VIEW dim_cliente AS
SELECT
  empresa_codigo,
  empresa_nome,
  codigo_cliente_omie,
  codigo_cliente_integracao,
  cnpj_cpf,
  razao_social,
  nome_fantasia,
  endereco,
  bairro,
  cidade,
  estado,
  cep,
  email,
  CASE
    WHEN pessoa_fisica = 'S' THEN TRUE
    WHEN pessoa_fisica = 'N' THEN FALSE
    ELSE NULL
  END AS pessoa_fisica,
  CASE
    WHEN inativo = 'S' THEN TRUE
    WHEN inativo = 'N' THEN FALSE
    ELSE NULL
  END AS inativo
FROM omie_clientes;
