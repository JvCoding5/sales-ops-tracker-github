-- Esforço de contato por canal e mês (SQLite).
-- Taxa de resposta = contatos realizados / (contatos + tentativas sem resposta).
SELECT substr(data, 1, 7) AS mes,
       COALESCE(canal, 'Sem canal') AS canal,
       SUM(tipo = 'contato')   AS contatos,
       SUM(tipo = 'tentativa') AS tentativas_sem_resposta,
       ROUND(100.0 * SUM(tipo = 'contato') / COUNT(*), 1) AS taxa_resposta_pct
FROM registros
WHERE tipo IN ('contato', 'tentativa')
GROUP BY mes, canal
ORDER BY mes, contatos DESC;
