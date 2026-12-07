-- Leads cujo último registro foi uma tentativa sem resposta (SQLite).
-- Mesma lógica da lista "Ficaram sem resposta" da tela Hoje.
WITH ultimo AS (
  SELECT lead_id, MAX(data) AS ultima_data FROM registros
  WHERE lead_id IS NOT NULL AND tipo <> 'impl_andamento' GROUP BY lead_id
)
SELECT l.empresa, l.contato, u.ultima_data,
       CAST(julianday('now') - julianday(u.ultima_data) AS INTEGER) AS dias_parado,
       r.canal
FROM ultimo u
JOIN registros r ON r.lead_id = u.lead_id AND r.data = u.ultima_data
JOIN leads l ON l.id = u.lead_id
WHERE r.tipo = 'tentativa'
  AND NOT EXISTS (SELECT 1 FROM registros x WHERE x.lead_id = u.lead_id AND x.data = u.ultima_data AND x.tipo <> 'tentativa')
GROUP BY l.id
ORDER BY dias_parado DESC
LIMIT 15;
