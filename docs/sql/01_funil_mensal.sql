-- Funil do mês: leads distintos em cada etapa (SQLite).
-- "Abordados" = teve contato ou tentativa; "Responderam" = teve contato realizado.
WITH r AS (
  SELECT substr(data, 1, 7) AS mes, COALESCE(lead_id, empresa) AS lead, tipo
  FROM registros
  WHERE tipo IN ('contato', 'tentativa', 'reuniao', 'contrato')
)
SELECT mes,
       COUNT(DISTINCT CASE WHEN tipo IN ('contato', 'tentativa') THEN lead END) AS abordados,
       COUNT(DISTINCT CASE WHEN tipo = 'contato'  THEN lead END)               AS responderam,
       COUNT(DISTINCT CASE WHEN tipo = 'reuniao'  THEN lead END)               AS com_reuniao,
       COUNT(DISTINCT CASE WHEN tipo = 'contrato' THEN lead END)               AS com_contrato
FROM r
GROUP BY mes
ORDER BY mes;
