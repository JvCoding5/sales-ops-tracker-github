-- Leads trabalhados no mês por origem (SQLite).
-- "Trabalhado" = teve contato, reunião, implantação ou contrato no mês (tentativa não conta).
-- A origem fica no JSON do lead (coluna dados), lida com json_extract.
SELECT COALESCE(NULLIF(json_extract(l.dados, '$.origem'), ''), 'Não informada') AS origem,
       COUNT(DISTINCT r.lead_id)                    AS leads,
       SUM(r.tipo = 'contato')                      AS contatos,
       SUM(r.tipo = 'reuniao')                      AS reunioes,
       SUM(r.tipo = 'contrato')                     AS contratos,
       ROUND(SUM(CASE WHEN r.tipo = 'contrato' THEN r.valor ELSE 0 END), 2) AS mensalidade_contratada
FROM registros r
JOIN leads l ON l.id = r.lead_id
WHERE r.tipo IN ('contato', 'reuniao', 'implantacao', 'contrato')
  AND r.data BETWEEN '2026-11-01' AND '2026-11-30'
GROUP BY origem
ORDER BY leads DESC;
