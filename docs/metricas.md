# Métricas e relatórios

Toda métrica parte da tabela `registros`, filtrada pelo **mês da coluna `data`**, mais os atributos do lead (origem, segmento, funil) e as tabelas `chamados`, `metas` e `info.contrato`. A mesma função de cálculo alimenta a tela, o PDF e o Excel, então os três mostram sempre o mesmo número.

As consultas SQL equivalentes estão em [`sql/`](sql) e foram conferidas contra os números do app com o banco de exemplo.

## Atividade comercial

| Métrica | Definição | Observação |
|---|---|---|
| **Contatos realizados** | Registros `contato` no mês | Conta só quando o cliente respondeu ou atendeu |
| **Tentativas sem resposta** | Registros `tentativa` no mês | **Não contam na meta.** Medem o esforço |
| **Tentativas no total** | contatos + tentativas | Todas as abordagens do mês |
| **Taxa de resposta** | contatos ÷ (contatos + tentativas) | Por canal em [`sql/02`](sql/02_taxa_resposta_por_canal.sql) |
| **Tentativas por resposta** | (contatos + tentativas) ÷ contatos | Quantas abordagens são precisas para conseguir uma resposta |
| **Leads abordados / que responderam** | Leads distintos com contato ou tentativa / com contato | "20 de 22 leads responderam" |
| **Reuniões, Implantações, Contratos** | Registros do tipo no mês | Implantação conta no mês da **finalização** |
| **Valor mensal contratado** | Soma de `valor` dos contratos do mês | Mensalidade |

Os cartões do Demonstrativo comparam com o mês anterior (por exemplo, "+3 vs out.") e mostram a série dos últimos 6 meses. Quando não existe histórico, aparece "1º mês com registros", em vez de comparar com zero.

## Funil do mês

Leads **distintos** em cada etapa, dentro do mês:

```text
Abordados  →  Responderam  →  Com reunião  →  Com contrato
(contato ou tentativa)  (contato)   (reuniao)      (contrato)
```

Cada mês é lido isoladamente. Por isso a etapa seguinte pode ter leads que não passaram pela anterior **naquele mês**: a reunião foi no mês anterior, ou nem foi registrada. Nesse caso, em vez de uma porcentagem, o app mostra "2 de 4 tiveram reunião no mês", para não esconder a quebra. Consulta: [`sql/01_funil_mensal.sql`](sql/01_funil_mensal.sql).

## Leads trabalhados por origem e segmento

"Trabalhado" é o lead com **contato, reunião, proposta, implantação ou contrato** no mês. Tentativa sem resposta não conta. Os leads são agrupados pela origem do cadastro (Indicação, Site, Evento setorial…) e pelo segmento, que vem da resposta da pré-qualificação. O lead sem origem aparece como "Não informada", com um aviso de quantos são.

O filtro "Datas: trabalhados" da lista de Leads usa **a mesma regra**, então a lista e o relatório batem. Consulta: [`sql/03`](sql/03_leads_trabalhados_por_origem.sql).

## Metas e ritmo

- **Meta do mês:** cadastrada em `metas` (contatos, reuniões, contratos, valor) ou herdada do contrato.
- **Esperado até hoje:** `meta × dias úteis já passados ÷ dias úteis do mês`, com feriados nacionais descontados.
- **Por dia útil para bater:** `(meta − realizado) ÷ dias úteis restantes`, arredondado para cima.
- **Situação:** "No ritmo", "Abaixo do ritmo" ou "Meta batida", comparando o realizado com o esperado até hoje.

## Pré-qualificação (score do lead)

São doze perguntas em três blocos: **Fit / ICP** (40 pontos), **Dor / Necessidade** (30) e **Potencial de avanço** (30). Cada opção de resposta tem pontos, e o total vai de 0 a 100:

| Score | Classificação | Próximo passo sugerido |
|---|---|---|
| ≥ 75 | Alta prioridade | Assessment, demonstração contextualizada, POC |
| 50–74 | Qualificado | Reunião exploratória, assessment |
| 30–49 | Nutrição | Nutrição |
| < 30 | Baixa prioridade | Nutrição |

O app também mostra quantas perguntas foram respondidas (`8/12`) e marca o lead como "incompleto" até todas serem respondidas.

## Remuneração variável (Relatório de desempenho)

Os indicadores e valores ficam no **contrato** (`info.contrato`). Os números deste repositório são fictícios. Para cada indicador:

```text
atingimento = realizado ÷ meta            (limitado a 100%)
variável    = valor máximo × atingimento
projeção    = realizado ÷ dias úteis passados × dias úteis do mês   (mês em andamento)
```

| Indicador | Como o realizado é medido |
|---|---|
| Leads efetivamente contatados | Pares distintos (lead, dia) com `contato`: dois contatos com o mesmo lead no mesmo dia contam uma vez |
| Reuniões qualificadas | Registros `reuniao` |
| Novos contratos | Registros `contrato` |
| Participação nas implantações | Implantações concluídas pelo vendedor ÷ total de implantações da empresa no mês (`metas.implantacoes_total`) |
| Atendimentos dentro do SLA | % de chamados no prazo (ver abaixo) |

## Suporte

| Métrica | Definição |
|---|---|
| **SLA por prioridade** | Prazo em **horas corridas** (Crítica 4h, Alta 8h, Média 24h e Baixa 72h no exemplo). Resolvido dentro do prazo = no prazo. Resolvido depois, **ou ainda aberto e já vencido** = fora do prazo. Aberto e ainda no prazo = em aberto, fora do percentual |
| **% no prazo** | no prazo ÷ (no prazo + fora do prazo) |
| **Tempo médio e mediana** | Da abertura à resolução, só dos resolvidos. A mediana aparece porque poucos chamados longos distorcem a média |
| **Em aberto (mês passado)** | Chamados abertos até o fim do mês e sem solução **naquela data**. Um chamado aberto em dezembro não aparece no relatório de novembro |
| **Clientes com mais chamados** | Ranking com o tempo médio por cliente |

Consulta: [`sql/04_sla_suporte.sql`](sql/04_sla_suporte.sql), que reproduz a regra do "aberto e vencido conta como fora".

## Implantações

- **Concluídas no mês:** entram no mês da finalização, com a duração em dias (`data − inicio`) e a duração média.
- **Em andamento:** iniciadas e não concluídas até o fim do mês (ou até hoje, no mês atual), com os dias decorridos.
- Aparecem no Demonstrativo e no Relatório de suporte. Consulta: [`sql/06_implantacoes.sql`](sql/06_implantacoes.sql).

## Os relatórios

| Relatório | Para quem | Conteúdo |
|---|---|---|
| **Demonstrativo comercial** (PDF e Excel) | Gestor, mensal | Cartões do mês, esforço de contato, funil, atividade por semana, leads por origem e segmento, score das pré-qualificações e listas detalhadas (contratos, implantações, reuniões, contatos e tentativas por lead) |
| **Relatório de desempenho** (PDF e Excel) | Vendedor e gestor | Metas do contrato com atingimento, variável estimada e projeção, funil e carteira |
| **Relatório de suporte** (PDF e Excel) | Gestor e CS | SLA por prioridade, origens, clientes com mais chamados, chamados do mês, em aberto e implantações |

Exemplos gerados com os dados fictícios: [`relatorios/`](relatorios).
