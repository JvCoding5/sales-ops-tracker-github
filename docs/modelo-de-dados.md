# Modelo de dados

O banco é um único arquivo **SQLite** (`dados/salesops.db`), criado e migrado pelo próprio servidor quando o app abre (`app/servidor.py`, função `criar_banco`). Não há ORM: as tabelas são criadas com `CREATE TABLE IF NOT EXISTS`, e as colunas novas de cada versão entram com `ALTER TABLE ... ADD COLUMN` depois de conferir o `PRAGMA table_info`.

## Visão geral

```mermaid
erDiagram
    EMPRESAS ||--o{ LEADS : "empresaId (no JSON)"
    EMPRESAS ||--o{ CLIENTES : empresa_id
    EMPRESAS ||--o{ REGISTROS : empresa_id
    LEADS ||--o{ REGISTROS : lead_id
    LEADS ||--o| CLIENTES : lead_id
    CLIENTES ||--o{ CHAMADOS : cliente_id
    CHAMADOS ||--o{ ANEXOS : chamado_id
    METAS }o--|| INFO : "contrato (JSON em info)"

    EMPRESAS { text id PK
               text nome
               text cnpj
               text origem
               text segmento
               int  frota
               int  rev }
    LEADS { text id PK
            text empresa
            text contato
            text responsavel
            text funil
            text etapa
            int  score
            text classificacao
            text dados "JSON"
            int  rev }
    REGISTROS { text id PK
                text lead_id FK
                text empresa_id FK
                text tipo
                text data
                text inicio
                text funil
                text canal
                text pessoa
                real valor }
    CLIENTES { text id PK
               text lead_id FK
               text empresa_id FK
               real mensalidade
               text etapa
               text situacao
               text crm_id }
    CHAMADOS { text id PK
               text cliente_id FK
               text prioridade
               text origem
               text aberto_em
               text resolvido_em }
    ANEXOS { text id PK
             text chamado_id FK
             blob dados }
    METAS { text mes PK
            int contatos
            int reunioes
            int contratos
            real valor
            int implantacoes_total }
    IMPORTACOES { text id PK
                  text tipo
                  int novos
                  int atualizados
                  text detalhe "JSON" }
    LIXEIRA { int id PK
              text tabela
              text item_id
              text dados "JSON" }
    INFO { text chave PK
           text valor }
```

**A tabela central é `registros`.** Cada linha é um fato datado da rotina comercial: um contato, uma tentativa, uma reunião, uma proposta, uma implantação ou um contrato. Quase todas as métricas são contagens e somas sobre ela, agrupadas por mês, tipo, canal, funil e pelos atributos do lead.

## Dicionário de dados

### `registros`: fatos do dia a dia comercial

| Coluna | Tipo | Descrição |
|---|---|---|
| `id` | TEXT PK | Gerado no app. Quem vem do CRM tem id determinístico: `ag<código da atividade>`, `agw<hash(lead\|dia)>` para dias de conversa de WhatsApp e `agc<código do negócio>` para contratos. É isso que torna a importação idempotente |
| `lead_id` | TEXT | Lead dono do registro. Vazio = registro "avulso", ligado só pelo nome da empresa |
| `empresa_id`, `empresa` | TEXT | Empresa do cadastro único, mais o nome gravado no momento |
| `tipo` | TEXT | `contato`, `tentativa`, `reuniao`, `proposta`, `implantacao`, `impl_andamento` ou `contrato` |
| `data` | TEXT (AAAA-MM-DD) | Data que define o **mês** em que o registro conta. Numa implantação, é a data de finalização |
| `inicio` | TEXT | Só para implantações: data de início. A duração é `data - inicio` |
| `funil` | TEXT | Prospecção, Vendas, Pós-venda ou Resgate |
| `canal` | TEXT | Ligação, WhatsApp, E-mail ou LinkedIn |
| `pessoa` | TEXT | Com quem foi o contato (uma das pessoas do lead) |
| `valor` | REAL | Mensalidade, no contrato e na proposta |
| `obs`, `criado_em` | TEXT | Observação e data/hora em que o registro foi gravado |

> **Por que `impl_andamento` é um tipo separado e não uma flag?** Todas as métricas filtram por `tipo`. Com um tipo próprio, a implantação em andamento fica fora de todas as contagens sem precisar mexer em nenhuma consulta. Quando ela é concluída, o registro muda de tipo e a `data` passa a ser a da finalização.

### `leads`: oportunidades

As colunas fixas são as que a lista e os filtros usam (`empresa`, `contato`, `responsavel`, `funil`, `etapa`, `score`, `classificacao`). O resto fica em **`dados` (JSON)**, porque a pré-qualificação tem dezenas de perguntas que mudaram ao longo das versões:

| Chave do JSON | Conteúdo |
|---|---|
| `pq` | Respostas da pré-qualificação: `{pergunta: {r: resposta, nota, em: data}}`. Dela sai o `score` (0 a 100) |
| `diag` | Diagnóstico de dores: perguntas com maturidade, frequência, impacto e urgência |
| `pessoas` | Pessoas do lead: `[{id, nome, cargo, telefone, email}]` |
| `origem`, `cidade`, `cargo`, `telefone`, `email`, `status` | Atributos do lead |
| `crmId`, `crmIds`, `crmFonte`, `crmAtualizacao` | Vínculo com o negócio do CRM: código principal, todos os códigos (quando a empresa tem mais de um negócio), qual código atualizou por último e quando |
| `valorNegocio`, `valoresNegocio` | Valor do negócio no CRM, usado como mensalidade da proposta |
| `inicioCRM` | Data de início do negócio no CRM (data de "entrada" do lead) |

`rev` é um contador de versão. Quando duas janelas do app editam o mesmo lead, o servidor recusa a gravação mais antiga (HTTP 409) em vez de sobrescrever.

### `empresas`: cadastro único

Uma empresa pode ter vários leads e ser cliente. O app junta duplicadas pelo CNPJ ou pelo nome normalizado (sem acento e sem caixa) e oferece a função **Juntar empresas**. Colunas: `nome`, `razao_social`, `cnpj`, `telefone`, `email`, `site`, `cidade`, `origem`, `segmento`, `responsavel`, `frota`, `obs`, `rev`.

### `clientes`: carteira do pós-venda

`mensalidade`, `etapa`, `inicio`, `situacao` (Ativo ou Cancelado), `responsavel`, `crm_id`, mais o vínculo com `lead_id` e `empresa_id`. Um cliente entra na carteira quando um contrato é registrado, ou quando é importado do funil de pós-venda do CRM.

### `chamados` e `anexos`: suporte

Os chamados têm `prioridade` (Baixa, Média, Alta ou Crítica), `origem` (dúvida, treinamento, bug, financeiro, sugestão…), `aberto_em` e `resolvido_em` com hora (`AAAA-MM-DDTHH:MM`), `descricao` e `solucao`. Os anexos (prints) ficam em BLOB numa tabela separada, para o estado do app carregar rápido.

### `metas`, `info`, `importacoes`, `lixeira`

- **`metas`:** uma linha por mês (`AAAA-MM`) com as metas de contatos, reuniões, contratos e valor, mais o total de implantações da empresa no mês, que é a base do percentual de participação.
- **`info`:** chave-valor. Guarda a versão do banco, a data de criação e o **contrato** (indicadores, metas, prazos de SLA e valores da remuneração variável) em JSON.
- **`importacoes`:** auditoria das importações. Uma linha por importação, com as contagens e o **detalhe** em JSON (cada linha da planilha, o que mudou, o antes e o depois). É dela que sai a tela "Histórico".
- **`lixeira`:** exclusão reversível. O item apagado é guardado em JSON e pode ser restaurado.

## Cópia no SQL Server

**Ferramentas > SQL Server** copia o banco para um SQL Server local (`servidor.py`, `sqlserver_sincronizar`):

- Todas as tabelas acima são copiadas, menos anexos e lixeira. Os tipos são convertidos assim: `INTEGER → BIGINT`, `REAL → FLOAT` e o resto vira `NVARCHAR(MAX)`.
- Três tabelas **abrem o JSON dos leads** para quem consulta em SQL ou no Power BI:
  - `lead_resumo`: uma linha por lead, com origem, segmento, funil, etapa, score, classificação e data da última interação;
  - `lead_pessoas`: uma linha por pessoa de cada lead;
  - `lead_respostas_pq`: uma linha por resposta da pré-qualificação (formato longo, bom para agrupar por pergunta).
- A cópia inteira é feita **numa transação**: `DROP` e `CREATE` das tabelas e `INSERT` com `executemany`. Quem está consultando continua vendo a cópia anterior completa até a nova terminar.
- Os comandos T-SQL são montados numa função separada (`sqlserver_sql`), que pode ser testada sem banco.

Consultas de exemplo: [sql/10_sqlserver_exemplos.sql](sql/10_sqlserver_exemplos.sql).
