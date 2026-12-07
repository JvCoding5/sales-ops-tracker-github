# Arquitetura

## Restrições que definiram o desenho

- **Roda no computador do vendedor** (Windows corporativo), sem servidor da empresa, sem nuvem e sem permissão de administrador.
- **Sem instalar banco nem dependências.** Só um Python que já existia na máquina (Anaconda).
- **Os dados ficam locais** e com backup automático.
- **Um usuário só**, mas com o app aberto em mais de uma aba às vezes.

## Visão geral

```mermaid
flowchart LR
    subgraph Navegador
      UI[index.html<br/>SPA em JS puro]
      XL[ExcelJS<br/>lê e gera .xlsx]
      PDF[jsPDF + AutoTable<br/>gera PDF]
    end
    subgraph "Python (biblioteca padrão)"
      HTTP[ThreadingHTTPServer<br/>API REST + arquivos]
      DB[(SQLite<br/>dados/salesops.db)]
      BK[Backup diário<br/>30 cópias]
      SQLS[Cópia SQL Server<br/>pyodbc, opcional]
    end
    CRM[Exportações do CRM .xlsx] --> UI
    UI <-->|JSON| HTTP
    HTTP --> DB
    DB --> BK
    DB --> SQLS --> MSSQL[(SQL Server<br/>SSMS / Power BI)]
    UI --> XL --> EXP[exportacoes/*.xlsx]
    UI --> PDF --> EXP
```

- **Front-end:** uma página só (`app/web/index.html`, cerca de 3.400 linhas), HTML, CSS e JavaScript sem frameworks nem build. O estado fica num objeto `S` em memória, carregado de `GET /api/estado`. As telas são funções que devolvem HTML (`viewHoje`, `viewDemo`, `viewSup`…). A navegação usa rotas com hash (`#/leads/<id>`).
- **Back-end:** `app/servidor.py` (cerca de 1.650 linhas) com `http.server.ThreadingHTTPServer`. Ele serve os arquivos estáticos e uma API JSON, valida e grava no SQLite, faz backup, organiza as pastas de exportação e, no Windows, cria o atalho "Abrir SalesOps".
- **Relatórios:** gerados no **navegador** (ExcelJS e jsPDF) e enviados ao servidor, que salva em `exportacoes/<tipo>/<mês>/`. Assim o PDF sai igual ao que se vê na tela, sem duplicar a lógica em Python.

## API

| Método | Rota | Uso |
|---|---|---|
| GET | `/api/estado` | Tudo que a interface precisa: leads, registros, clientes, chamados, empresas, metas, contrato e lixeira |
| PUT/DELETE | `/api/(leads\|registros\|clientes\|chamados\|empresas)/<id>` | Grava ou exclui um item (a exclusão vai para a lixeira) |
| POST | `/api/lote` | Gravação em lote numa transação (importações) |
| GET | `/api/importacoes`, `/api/importacoes/<id>` | Histórico e detalhe das importações |
| PUT | `/api/metas/<AAAA-MM>`, `/api/contrato` | Metas do mês e contrato |
| GET/POST | `/api/lixeira`, `/api/lixeira/<n>/restaurar` | Lixeira |
| POST | `/api/exportar?pasta=&nome=` | Salva um relatório gerado no navegador |
| POST | `/api/backup`, `/api/abrir` | Backup manual e abrir pasta no Explorer |
| GET/POST | `/api/sqlserver`, `/api/sqlserver/sincronizar`, `/api/sqlserver/instalar` | Cópia no SQL Server |
| GET | `/api/versao` | Versão em execução (atualização automática) |

## Decisões técnicas

| Decisão | Por quê | Custo |
|---|---|---|
| **SQLite + JSON por lead** | Zero instalação. A pré-qualificação mudou de perguntas várias vezes, e com JSON isso não exige migração | Consultar campos do JSON pede `json_extract`. Por isso a cópia no SQL Server abre o JSON em tabelas (`lead_resumo`, `lead_respostas_pq`) |
| **Regras de importação no front-end** | A planilha já é lida no navegador. Assim a prévia simula exatamente o que vai ser gravado, usando o mesmo código | A validação final fica duplicada no servidor (tipos, datas, valores), de propósito |
| **Gravação em lote numa transação** | A importação entra inteira ou não entra. Nunca fica metade gravada | — |
| **`rev` por lead e empresa** | Duas abas abertas não sobrescrevem a edição uma da outra. O servidor responde 409 com a versão atual | — |
| **Exclusão vai para a lixeira** | Proteção contra erro do usuário. Restaurar é um clique | Um pouco de espaço no banco |
| **Backup diário automático** | Os dados ficam num computador pessoal | 30 arquivos `.db` em `backups/` |
| **Atualização sem reinstalar** | Os arquivos novos substituem os antigos. O servidor antigo percebe a versão nova e reinicia sozinho | — |
| **Sem dependências Python** | Ambiente corporativo, sem `pip` garantido | O `pyodbc`, só para o SQL Server, é instalado pelo próprio app quando necessário |

## Testes

O projeto não tem uma suíte formal. Cada versão foi testada assim:

- `node --check` no JavaScript extraído do HTML e `py_compile` no servidor;
- **testes ponta a ponta com Playwright** contra uma cópia do banco real: importar, reimportar (idempotência), conferir números em fuso de Brasília, gerar PDF e Excel e ler o resultado com `pdftotext` e `openpyxl`;
- conferência cruzada entre as consultas SQL deste repositório e os números do app.

Um próximo passo natural seria transformar esses roteiros em uma suíte automatizada (pytest para o servidor, Playwright Test para a interface).
