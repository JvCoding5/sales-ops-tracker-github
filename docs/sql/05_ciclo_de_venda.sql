-- Ciclo de venda: dias do primeiro contato (ou tentativa) até o contrato, por lead (SQLite).
WITH primeiro AS (
  SELECT lead_id, MIN(data) AS primeiro_toque
  FROM registros WHERE tipo IN ('contato', 'tentativa') GROUP BY lead_id
), contrato AS (
  SELECT lead_id, empresa, MIN(data) AS data_contrato, MAX(valor) AS mensalidade
  FROM registros WHERE tipo = 'contrato' GROUP BY lead_id, empresa
)
SELECT c.empresa, p.primeiro_toque, c.data_contrato,
       CAST(julianday(c.data_contrato) - julianday(p.primeiro_toque) AS INTEGER) AS dias_ate_fechar,
       c.mensalidade
FROM contrato c JOIN primeiro p ON p.lead_id = c.lead_id
ORDER BY dias_ate_fechar;
