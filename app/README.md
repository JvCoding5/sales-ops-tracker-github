# app/: o sistema

Esta pasta contém o app inteiro: um **back-end** em Python e um **front-end** em uma única página HTML. Não há nada para instalar além do Python.

```
app/
├── servidor.py        back-end: API, banco SQLite, validação, backups
├── web/
│   ├── index.html     front-end: telas, ETL do CRM, métricas e relatórios
│   ├── vendor/        bibliotecas de terceiros (ExcelJS, jsPDF + AutoTable)
│   ├── fonts/         fontes locais (o app funciona sem internet)
│   └── salesops.ico   ícone do atalho
└── modelos/           modelos de formulário em Excel (pré-qualificação e diagnóstico)
```

## Como as partes conversam

```mermaid
flowchart LR
    U[Usuário] --> F["web/index.html<br/>(navegador)"]
    F -- "pedidos HTTP em JSON<br/>(API)" --> B["servidor.py<br/>(Python)"]
    B --> D[("dados/salesops.db<br/>SQLite")]
    F -- "PDF e Excel gerados no navegador" --> B
    B --> E["exportacoes/&lt;tipo&gt;/&lt;mês&gt;/"]
```

1. O `servidor.py` sobe em `http://salesops.localhost:8765` (só no próprio computador) e abre o navegador.
2. O `index.html` pede **todos os dados de uma vez** (`GET /api/estado`) e guarda em memória.
3. Telas, filtros e métricas são calculados no navegador.
4. Cada alteração volta ao servidor (`PUT`, `DELETE` ou `POST /api/lote`), que **valida e grava** no SQLite.

## Quem faz o quê

| | `servidor.py` (back-end) | `index.html` (front-end) |
|---|---|---|
| Banco | Cria, migra e grava no SQLite | Nunca acessa o banco diretamente |
| Regras | Valida tipos, datas, valores e ids antes de gravar | Aplica as regras de negócio do ETL do CRM |
| Métricas | — | Calcula contatos, taxa de resposta, funil, metas e SLA |
| Relatórios | Salva o arquivo na pasta certa | Gera o PDF e o Excel |
| Segurança dos dados | Transação única, lixeira, backup diário, controle de versão (HTTP 409) | Mostra a prévia antes de gravar |

## `servidor.py`

Cerca de 2.000 linhas, todas com **docstrings em português**. O topo do arquivo tem um mapa das seções:

| Seção | Funções principais |
|---|---|
| Banco: criação e migração | `criar_banco` |
| Backups | `fazer_backup`, `backup_antes_de_atualizar` |
| Validação e gravação | `salvar_lead`, `salvar_registro`, `salvar_chamado`, `gravar_lote` |
| Exclusão segura | `checar_exclusao`, `mover_para_lixeira`, `restaurar_da_lixeira` |
| API HTTP | `class Handler` (`do_GET`, `do_PUT`, `do_DELETE`, `do_POST`) |
| Cópia para o SQL Server | `sqlserver_dados`, `sqlserver_sincronizar` |
| Inicialização | `main` |

A lista completa de rotas da API está em [docs/arquitetura.md](../docs/arquitetura.md#api).

## `web/index.html`

Uma página única (cerca de 3.400 linhas) com HTML, CSS e JavaScript puros, sem frameworks e sem etapa de build. As funções mais importantes para entender os dados:

| Assunto | Funções |
|---|---|
| **ETL: leitura** | `crmLer` (detecta se a planilha é de Negócios ou Atividades), `agDataHora` (corrige o fuso horário) |
| **ETL: transformação** | `agNegLer` / `agNegGravar` (negócios → leads, contratos e carteira), `agAtvLer` / `agAtvGravar` (atividades → registros), `agConversa` (lê a conversa de WhatsApp dia a dia) |
| **ETL: carga** | `impSimular` (simula a gravação), `impDiff` (monta a prévia), depois um único `POST /api/lote` |
| **Métricas** | `demoData` (números do mês), `metaDo` (meta do mês), `diasUteis` (ritmo da meta), `slaStatus` (SLA dos chamados), `pqCalc` (score da pré-qualificação) |
| **Relatórios** | `demoPdf`, `demoXlsx`, `leadsListaXlsx` |
| **Telas** | `viewHoje`, `viewDemo`, `viewSup` |

As regras do ETL estão explicadas em [docs/etl-crm.md](../docs/etl-crm.md) e as métricas em [docs/metricas.md](../docs/metricas.md).

## Rodar

Na raiz do repositório:

```bash
mkdir dados
cp exemplos/salesops_exemplo.db dados/salesops.db
python app/servidor.py
```

O app abre em http://salesops.localhost:8765. O banco, os backups e os relatórios ficam fora desta pasta (`dados/`, `backups/`, `exportacoes/`), e o `.gitignore` impede que subam para o GitHub.
