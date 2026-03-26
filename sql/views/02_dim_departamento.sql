-- Hierarquia de departamentos (após processamento no pipeline)
CREATE OR REPLACE VIEW dim_departamento AS
SELECT
  empresa_codigo,
  empresa_nome,
  structure AS codigo_estrutura,
  description AS descricao,
  depth AS profundidade,
  level_1 AS nivel_1,
  level_2 AS nivel_2,
  level_3 AS nivel_3,
  level_4 AS nivel_4,
  level_desc_1 AS descricao_nivel_1,
  level_desc_2 AS descricao_nivel_2,
  level_desc_3 AS descricao_nivel_3,
  level_desc_4 AS descricao_nivel_4
FROM omie_departamentos;
