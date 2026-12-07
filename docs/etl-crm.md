# ETL: do CRM para o app

O vendedor registra tudo **só no CRM**: ligações, conversas de WhatsApp salvas, reuniões, propostas e negócios ganhos. O app recebe as **exportações em Excel** do CRM, sem integração por API, e transforma cada linha em leads e registros com regras explícitas.

Código: `app/web/index.html`, seção *"Importar do CRM"* (funções `crmLer`, `agNegLer`/`agNegGravar` e `agAtvLer`/`agAtvGravar`).

## Fluxo

```mermaid
flowchart LR
    A[Exportação do CRM<br/>.xlsx] --> B{Detecta o layout<br/>pelo cabeçalho}
    B -->|Negócios| N[agNegLer<br/>1 linha = 1 negócio]
    B -->|Atividades| T[agAtvLer<br/>1 linha = 1 atividade<br/>ou N dias de conversa]
    B -->|Empresas| E[cadastro de empresas]
    N --> S[Simulação<br/>impSimular]
    T --> S
    E --> S
    S --> P[Prévia: novo / atualizado /<br/>sem mudança / já existia / erro]
    P -->|usuário confirma| G[Gravação em lote<br/>1 transação]
    G --> H[(SQLite)]
    G --> I[Histórico da importação<br/>tabela importacoes]
```

1. **Extract.** A planilha é lida no navegador com ExcelJS. O tipo de exportação é reconhecido pelas colunas: `Código da atividade` + `Tipo de atividade` indica Atividades, `Título do negócio` ou `Empresa relacionada` indica Negócios. Uma planilha desconhecida é recusada com uma mensagem explicando o motivo.
2. **Transform.** Cada linha vira um objeto do app. As regras estão abaixo.
3. **Load.** Primeiro a gravação roda **como simulação**: todas as escritas vão para uma estrutura em memória (`LOTE`), e o estado é restaurado no final. A diferença entre antes e depois (`impDiff`) gera a prévia linha a linha. Só depois da confirmação tudo vai ao servidor num **único `POST /api/lote`**, gravado numa transação SQLite (`gravar_lote`): ou entra tudo, ou nada.

## Negócios → leads, contratos e carteira

| Situação do negócio | Resultado |
|---|---|
| Qualquer funil de venda | Cria ou atualiza o **lead**: funil, etapa, responsável, valor, data de início e contatos |
| Status **Ganho**, valor > 0, conclusão a partir da data de corte | Registro **contrato** (`agc<código>`) na data de conclusão, com o valor como mensalidade, e o **cliente** entra na carteira |
| Ganho com valor R$ 0 | Não vira contrato e aparece num aviso na prévia |
| Funil de **pós-venda** | Vira **cliente da carteira** (mensalidade, etapa, situação), não lead |

Detalhes:

- **Célula vazia não apaga dado.** Se o CRM vier sem etapa ou sem responsável, o valor que já estava no app é mantido.
- **Vários negócios da mesma empresa** caem no mesmo lead. O lead guarda todos os códigos (`crmIds`), e os campos vêm do negócio **atualizado por último**. No empate, vale o maior código. Sem essa regra, reimportar o mesmo arquivo fazia a etapa alternar entre os negócios.
- **Contrato já lançado à mão** para o lead não é duplicado: a prévia mostra "Já existia".

## Atividades → registros do demonstrativo

| Tipo no CRM | Condição | Registro no app | Data |
|---|---|---|---|
| Ligação / E-mail | Finalizada | `contato` | Finalização |
| Ligação / E-mail | Não finalizada e prazo **vencido** | `tentativa` (sem resposta) | Prazo |
| Ligação / E-mail | Prazo no futuro | não entra | — |
| WhatsApp com conversa salva | Para **cada dia** em que o vendedor escreveu | `contato` se o cliente também escreveu no dia, senão `tentativa` | O dia da conversa |
| Reunião / Visita | Finalizada | `reuniao` | Finalização |
| Proposta | Finalizada | `proposta`, com a mensalidade = valor do negócio | **Criação** da tarefa |
| Nota | — | não entra | — |

### O caso do WhatsApp

Quando o vendedor salva uma conversa, o CRM cria uma atividade **já finalizada** com o texto da conversa na descrição:

```text
[13:34, 09/11/2026] Ana Vendedora | SalesOps: Oi, Diego, tudo bem? ...
[13:41, 09/11/2026] Diego | Cliente: Oi Ana, tudo bem sim!
[10:21, 12/11/2026] Ana Vendedora | SalesOps: Diego, retomando o assunto...
```

Contar "1 atividade finalizada = 1 contato" inflaria a meta, porque a conversa salva vem finalizada mesmo quando o cliente nunca respondeu. A função `agConversa` faz o parse das linhas `[hora, dd/mm/aaaa] autor: mensagem`, agrupa por dia e marca quem escreveu. O vendedor é reconhecido pelo nome (`AG_EU`). No exemplo acima, a conversa vira **contato em 09/11** e **tentativa em 12/11**.

Limites conhecidos, mostrados na prévia ou documentados:

- **Só áudio:** a conversa salva só com áudio não tem texto, então não dá para saber quem falou.
- **Robô:** a resposta automática de um robô do cliente conta como "o cliente escreveu".
- **Nome no WhatsApp:** se o vendedor mudar o próprio nome, o padrão `AG_EU` precisa ser ajustado.

### Vínculo com o lead

Cada atividade procura o lead nesta ordem: código do negócio (incluindo os `crmIds` extras), nome da empresa, título do negócio sem o prefixo numérico e, por fim, a pessoa relacionada. A pessoa também é lembrada entre linhas: se uma conversa veio ligada ao negócio e outra só à pessoa, as duas acham o mesmo lead. Sem nenhum vínculo, o registro entra como **avulso**, só com o nome da empresa.

## Qualidade e confiabilidade

| Problema | Como foi tratado |
|---|---|
| **Reimportar o mesmo arquivo** | Os ids são determinísticos (`ag<código>`, `agw<hash(lead\|dia)>`, `agc<código>`). Reimportar atualiza, não duplica. Testado: a segunda importação do mesmo arquivo dá 100% "sem mudança" |
| **Atividade que mudou no CRM** | Uma ligação agendada (tentativa) que depois foi finalizada passa a ser contato no mesmo registro |
| **Mesma conversa salva duas vezes** | O registro do dia é o mesmo (hash de lead + dia). Os dois lados são juntados, e contato vence tentativa |
| **Registro já lançado à mão** | Mesmo lead, dia, tipo e canal = "Já existia". Não duplica a transição do processo manual para o CRM |
| **Fuso horário** | O ExcelJS entrega a hora da célula como se fosse UTC. Sem correção, uma atividade às 01:30 em Brasília caía no dia anterior, e o prazo das tarefas "vencia" 3 horas antes. `agDataHora` converte com `getUTC*` para a hora local. Testado com `timezoneId: America/Sao_Paulo` |
| **Período já lançado à mão** | **Data de corte** ("Importar registros a partir de"): o que tem data anterior não entra, e a prévia diz quantos ficaram de fora |
| **Mensalidade da proposta** | Vem do valor do negócio, de preferência do próprio negócio da atividade (`valoresNegocio[código]`). Fica **congelada** na primeira importação com valor, então um desconto dado depois na negociação não muda a proposta enviada |
| **Dados inválidos** | Validação no servidor: tipo, canal, datas (sem futuro), valores e ids. Linhas com erro aparecem na prévia e não entram |
| **Auditoria** | Cada importação fica na tabela `importacoes`, com o detalhe de cada linha e o antes e depois. O resumo pode ser baixado em Excel |

## Como testar

O repositório traz exportações fictícias no layout do CRM em [`exemplos/`](../exemplos):

1. Abra o app com o banco vazio.
2. Em **Importar > Importar do CRM**, coloque a data de corte em 01/09/2026.
3. Envie `crm_negocios_exemplo.xlsx`. Na prévia: 52 negócios novos e o aviso de 5 contratos.
4. Envie `crm_atividades_exemplo.xlsx`. Na prévia: os registros e o que ficou de fora (notas, tarefas futuras, reuniões não finalizadas).
5. Envie as Atividades de novo. Tudo aparece como **"sem mudança"**.

O script [`scripts/popular_exemplo.js`](../scripts/popular_exemplo.js) faz esses passos com Playwright e foi usado para gerar o banco de exemplo.
