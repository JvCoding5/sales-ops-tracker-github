-- SLA do suporte por prioridade, chamados abertos no mês (SQLite).
-- Prazo em horas corridas por prioridade (o app lê esses prazos do cadastro do contrato).
-- Regra do app: chamado ainda aberto que já passou do prazo conta como "fora do prazo";
-- só fica "em aberto" o que ainda está dentro do prazo.
WITH prazo(prioridade, horas) AS (
  VALUES ('Crítica', 4), ('Alta', 8), ('Média', 24), ('Baixa', 72)
), c AS (
  SELECT ch.prioridade, p.horas,
         (julianday(COALESCE(ch.resolvido_em, datetime('now', 'localtime'))) - julianday(ch.aberto_em)) * 24 AS horas_decorridas,
         ch.resolvido_em IS NOT NULL AS resolvido
  FROM chamados ch JOIN prazo p ON p.prioridade = ch.prioridade
  WHERE ch.aberto_em >= '2026-11-01' AND ch.aberto_em < '2026-12-01'
)
SELECT prioridade,
       horas                                               AS prazo_h,
       COUNT(*)                                            AS chamados,
       SUM(resolvido AND horas_decorridas <= horas)        AS no_prazo,
       SUM(horas_decorridas > horas)                       AS fora_do_prazo,
       SUM(NOT resolvido AND horas_decorridas <= horas)    AS em_aberto,
       ROUND(100.0 * SUM(resolvido AND horas_decorridas <= horas)
             / NULLIF(SUM((resolvido AND horas_decorridas <= horas) OR horas_decorridas > horas), 0), 1) AS pct_no_prazo
FROM c
GROUP BY prioridade, horas
ORDER BY horas;
