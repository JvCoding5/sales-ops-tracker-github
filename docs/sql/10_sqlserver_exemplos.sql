-- Exemplos em T-SQL para a cópia no SQL Server (Ferramentas > SQL Server no app).
-- A cópia traz as tabelas do app e três tabelas "abertas" a partir do JSON dos leads:
-- dbo.lead_resumo, dbo.lead_pessoas e dbo.lead_respostas_pq.

-- 1) Funil do mês: leads distintos por etapa
SELECT LEFT(r.data, 7) AS mes,
       COUNT(DISTINCT CASE WHEN r.tipo IN ('contato', 'tentativa') THEN COALESCE(r.lead_id, r.empresa) END) AS abordados,
       COUNT(DISTINCT CASE WHEN r.tipo = 'contato'  THEN COALESCE(r.lead_id, r.empresa) END) AS responderam,
       COUNT(DISTINCT CASE WHEN r.tipo = 'reuniao'  THEN COALESCE(r.lead_id, r.empresa) END) AS com_reuniao,
       COUNT(DISTINCT CASE WHEN r.tipo = 'contrato' THEN COALESCE(r.lead_id, r.empresa) END) AS com_contrato
FROM dbo.registros AS r
GROUP BY LEFT(r.data, 7)
ORDER BY mes;
GO

-- 2) Leads trabalhados no mês por origem, usando a tabela aberta lead_resumo
SELECT COALESCE(NULLIF(lr.origem, ''), 'Não informada') AS origem,
       COUNT(DISTINCT r.lead_id) AS leads,
       SUM(CASE WHEN r.tipo = 'contato'  THEN 1 ELSE 0 END) AS contatos,
       SUM(CASE WHEN r.tipo = 'reuniao'  THEN 1 ELSE 0 END) AS reunioes,
       SUM(CASE WHEN r.tipo = 'contrato' THEN 1 ELSE 0 END) AS contratos,
       SUM(CASE WHEN r.tipo = 'contrato' THEN r.valor ELSE 0 END) AS mensalidade_contratada
FROM dbo.registros AS r
JOIN dbo.lead_resumo AS lr ON lr.lead_id = r.lead_id
WHERE r.tipo IN ('contato', 'reuniao', 'implantacao', 'contrato')
  AND r.data BETWEEN '2026-11-01' AND '2026-11-30'
GROUP BY COALESCE(NULLIF(lr.origem, ''), 'Não informada')
ORDER BY leads DESC;
GO

-- 3) Ciclo de venda: dias do primeiro toque até o contrato
WITH primeiro AS (
  SELECT lead_id, MIN(data) AS primeiro_toque
  FROM dbo.registros WHERE tipo IN ('contato', 'tentativa') GROUP BY lead_id
), contrato AS (
  SELECT lead_id, empresa, MIN(data) AS data_contrato, MAX(valor) AS mensalidade
  FROM dbo.registros WHERE tipo = 'contrato' GROUP BY lead_id, empresa
)
SELECT c.empresa, p.primeiro_toque, c.data_contrato,
       DATEDIFF(DAY, CAST(p.primeiro_toque AS date), CAST(c.data_contrato AS date)) AS dias_ate_fechar,
       c.mensalidade
FROM contrato AS c
JOIN primeiro AS p ON p.lead_id = c.lead_id
ORDER BY dias_ate_fechar;
GO

-- 4) Respostas da pré-qualificação por pergunta (tabela aberta lead_respostas_pq)
SELECT pergunta, resposta, COUNT(*) AS leads
FROM dbo.lead_respostas_pq
WHERE resposta IS NOT NULL
GROUP BY pergunta, resposta
ORDER BY pergunta, leads DESC;
GO
