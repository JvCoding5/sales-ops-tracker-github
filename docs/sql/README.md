# Consultas SQL

Consultas sobre o banco do app (`dados/salesops.db`, SQLite) e sobre a cópia no SQL Server. Todas foram rodadas no banco de exemplo (`exemplos/salesops_exemplo.db`), e os resultados de novembro foram conferidos contra os números que o app mostra no Demonstrativo e no Relatório de suporte.

| Arquivo | Pergunta que responde |
|---|---|
| [01_funil_mensal.sql](01_funil_mensal.sql) | Quantos leads distintos passaram por cada etapa em cada mês? |
| [02_taxa_resposta_por_canal.sql](02_taxa_resposta_por_canal.sql) | Qual canal tem melhor taxa de resposta? |
| [03_leads_trabalhados_por_origem.sql](03_leads_trabalhados_por_origem.sql) | De onde vêm os leads que de fato avançam? (lê a origem do JSON do lead) |
| [04_sla_suporte.sql](04_sla_suporte.sql) | Quantos chamados foram resolvidos no prazo, por prioridade? |
| [05_ciclo_de_venda.sql](05_ciclo_de_venda.sql) | Quantos dias do primeiro contato até o contrato? |
| [06_implantacoes.sql](06_implantacoes.sql) | Quanto dura uma implantação e quais estão em andamento? |
| [07_leads_para_retomar.sql](07_leads_para_retomar.sql) | Quais leads pararam numa tentativa sem resposta? |
| [10_sqlserver_exemplos.sql](10_sqlserver_exemplos.sql) | As mesmas análises em T-SQL, usando as tabelas abertas da cópia no SQL Server |

## Como rodar

```bash
sqlite3 exemplos/salesops_exemplo.db < docs/sql/01_funil_mensal.sql
```

Ou abra o `.db` no DB Browser for SQLite e cole a consulta.

## Resultados no banco de exemplo

**Funil mensal** (`01`):

| mês | abordados | responderam | com reunião | com contrato |
|---|---|---|---|---|
| 2026-09 | 17 | 13 | 3 | 0 |
| 2026-10 | 22 | 17 | 9 | 2 |
| 2026-11 | 22 | 19 | 2 | 3 |
| 2026-12 (parcial) | 11 | 6 | 1 | 0 |

Novembro bate com o Demonstrativo: 22 leads abordados, 19 responderam e 34 contatos contra 42 tentativas.

**SLA de novembro** (`04`):

| prioridade | prazo | chamados | no prazo | fora | % no prazo |
|---|---|---|---|---|---|
| Crítica | 4h | 3 | 2 | 1 | 66,7% |
| Alta | 8h | 2 | 2 | 0 | 100% |
| Média | 24h | 4 | 3 | 1 | 75% |
| Baixa | 72h | 6 | 4 | 2 | 66,7% |

A primeira versão desta consulta dava "2 em aberto" na prioridade Baixa, enquanto o app dava "2 fora do prazo". A diferença estava na regra: para o app, um chamado **ainda aberto e já vencido** conta como fora do prazo. A consulta foi corrigida para seguir a mesma regra.
