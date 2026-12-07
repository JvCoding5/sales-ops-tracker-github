# SalesOps Tracker

**App local de operações comerciais.** Leva as atividades de vendas do CRM para um banco SQLite, organiza o funil e gera os relatórios mensais que o gestor recebe (PDF e Excel), sem retrabalho de digitação.

> Projeto real, usado no dia a dia por um vendedor B2B (SaaS para locadoras de veículos). Aqui o nome da empresa e do CRM foram trocados e **todos os dados são fictícios**, gerados por script.

![Tela Hoje](docs/img/01_hoje.png)

---

## O problema

O processo comercial acontecia em três lugares: WhatsApp e telefone (onde o contato acontece), o CRM (onde a empresa registra) e planilhas manuais (de onde saía o relatório do gestor). Cada contato era registrado duas ou três vezes, os números do mês divergiam e o relatório demorava para sair.

## A solução

Um app que roda no computador do vendedor (Python + SQLite, sem nuvem e sem instalação de banco) e:

1. **Importa as exportações do CRM** (negócios e atividades) e transforma cada atividade em registro com regra explícita: contato realizado, tentativa sem resposta, reunião, proposta ou contrato. A importação é idempotente, mostra uma prévia antes de gravar e guarda histórico.
2. **Lê as conversas de WhatsApp salvas no CRM** e decide, **dia a dia**, se houve contato (o cliente respondeu) ou só tentativa.
3. **Calcula as métricas do mês**: funil, taxa de resposta, leads trabalhados por origem e segmento, ritmo da meta, SLA do suporte e duração das implantações.
4. **Gera os relatórios** em PDF e Excel no padrão visual da empresa.
5. **Copia o banco para o SQL Server**, abrindo o JSON dos leads em tabelas, para consultas no SSMS ou no Power BI.

## Destaques para dados

| Tema | Onde ver |
|---|---|
| **Modelagem**: 10 tabelas SQLite, JSON para os campos flexíveis do lead e migrações automáticas | [docs/modelo-de-dados.md](docs/modelo-de-dados.md) |
| **ETL do CRM**: detecção do layout, regras de negócio, deduplicação, idempotência, fuso horário, data de corte e simulação antes de gravar | [docs/etl-crm.md](docs/etl-crm.md) |
| **Métricas**: definição de cada indicador e de que tabela e coluna ele vem | [docs/metricas.md](docs/metricas.md) |
| **SQL**: consultas de exemplo (SQLite e T-SQL), conferidas contra os números do app | [docs/sql/](docs/sql) |
| **Decisões**: por que cada regra é como é, com os trade-offs | [docs/decisoes.md](docs/decisoes.md) |
| **Arquitetura**: servidor HTTP em Python puro, SPA em um arquivo e API REST simples | [docs/arquitetura.md](docs/arquitetura.md) |
| **Uso de IA**: o que eu decidi, o que a IA escreveu e como validei o resultado | [docs/uso-de-ia.md](docs/uso-de-ia.md) |

## Telas

| | |
|---|---|
| ![Demonstrativo](docs/img/05_demonstrativo.png) **Demonstrativo do mês** | ![Importação](docs/img/08_importacao_crm_previa.png) **Prévia da importação do CRM.** Na segunda importação do mesmo arquivo, nada muda |
| ![Lead](docs/img/02_lead_prequalificacao.png) **Pré-qualificação com score** | ![Suporte](docs/img/07_suporte.png) **Suporte e SLA** |

Relatórios gerados com os dados de exemplo: [docs/relatorios/](docs/relatorios), com Demonstrativo comercial, Relatório de desempenho e Relatório de suporte, cada um em PDF e Excel.

<p>
<img src="docs/img/rel_Demonstrativo_Comercial-1.png" width="32%">
<img src="docs/img/rel_Relatorio_Desempenho-1.png" width="32%">
<img src="docs/img/rel_Relatorio_Suporte-1.png" width="32%">
</p>

## Como rodar

Requisitos: **Python 3.9+**. Não há dependências externas, só a biblioteca padrão.

```bash
git clone <este repositório> && cd sales-ops-tracker

# opcional: começar com os dados fictícios
mkdir dados && cp exemplos/salesops_exemplo.db dados/salesops.db

python app/servidor.py
# abre http://salesops.localhost:8765 no navegador
```

O app cria `dados/` (banco), `backups/` (cópia diária) e `exportacoes/` (relatórios) ao lado da pasta `app/`. Essas pastas ficam fora do Git.

Para testar a importação, vá em **Importar > Importar do CRM** e envie `exemplos/crm_negocios_exemplo.xlsx` e depois `exemplos/crm_atividades_exemplo.xlsx`. Com o banco de exemplo já carregado, a prévia mostra tudo como "sem mudança".

## Estrutura

```
app/
  servidor.py          servidor HTTP + API + SQLite + cópia para SQL Server (Python puro)
  web/index.html       interface (HTML/CSS/JS em um arquivo), regras de importação, métricas e relatórios
  web/vendor/          ExcelJS, jsPDF e jsPDF-AutoTable (rodam no navegador, sem internet)
  modelos/             modelos Excel (formulário de pré-qualificação e diagnóstico)
docs/                  documentação, consultas SQL, prints e relatórios de exemplo
exemplos/              exportações fictícias do CRM (.xlsx) e banco de exemplo (.db)
scripts/               geração dos dados fictícios
CHANGELOG.md           histórico das 38 versões
```

## Stack

- **Back-end:** Python (`http.server`, `sqlite3`, `threading`), sem frameworks.
- **Banco:** SQLite, com controle de versão por linha (`rev`) para não sobrescrever o que outra janela gravou, e backup diário automático.
- **Front-end:** HTML, CSS e JavaScript puros, em uma página só.
- **Relatórios:** ExcelJS (xlsx) e jsPDF com AutoTable (PDF), gerados no navegador.
- **Integração:** cópia opcional para o SQL Server via `pyodbc`, com autenticação do Windows.

## Sobre os dados deste repositório

- As empresas, pessoas, telefones, e-mails, valores e conversas são **fictícios**, criados por [`scripts/gerar_exportacoes_crm.py`](scripts/gerar_exportacoes_crm.py) com semente fixa.
- O banco de exemplo foi populado **pelo próprio app**, importando essas exportações. Assim ele também serve de teste ponta a ponta do ETL ([`scripts/popular_exemplo.js`](scripts/popular_exemplo.js)).
- As metas e os valores do "contrato" (remuneração variável) são exemplos e não correspondem a nenhum contrato real.
