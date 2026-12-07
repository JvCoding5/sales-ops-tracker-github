-- Implantações: duração (início -> finalização) e as que estão em andamento (SQLite).
SELECT empresa,
       inicio,
       CASE WHEN tipo = 'implantacao' THEN data END AS finalizacao,
       CASE WHEN tipo = 'implantacao'
            THEN CAST(julianday(data) - julianday(inicio) AS INTEGER)
            ELSE CAST(julianday('now') - julianday(inicio) AS INTEGER) END AS dias,
       CASE WHEN tipo = 'implantacao' THEN 'Concluída' ELSE 'Em andamento' END AS situacao
FROM registros
WHERE tipo IN ('implantacao', 'impl_andamento') AND inicio IS NOT NULL
ORDER BY situacao, inicio;
