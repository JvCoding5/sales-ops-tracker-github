# Como usei IA neste projeto

Este projeto foi construído com a ajuda de um assistente de IA: o **Claude Opus 5.5**, da Anthropic. A maior parte do código foi escrita pela IA. O problema, as regras de negócio, as decisões e a validação com dados reais foram meus.

Prefiro deixar isso claro, porque é assim que eu trabalho: uso a IA como ferramenta para construir mais rápido, e a minha responsabilidade é saber **o que** precisa ser feito, **por que** e **se o resultado está certo**.

## Quem fez o quê

| Eu | A IA |
|---|---|
| Identifiquei o problema: números que não batiam entre o CRM e as planilhas | Propôs a arquitetura e escreveu a maior parte do código |
| Defini as regras de negócio: o que é contato, o que é tentativa, que data vale para cada registro | Transformou as regras em código e apresentou opções quando havia mais de um caminho |
| Escolhi entre as opções e mudei as que não faziam sentido na prática | Escreveu as consultas SQL, a documentação e os scripts de teste |
| Usei o app no dia a dia, com dados reais, e reportei cada erro (geralmente com print da tela) | Investigou os erros, corrigiu e testou as correções |
| Conferi os números do app contra o CRM e os relatórios que eu já mandava ao gestor | Conferiu o próprio código com testes automáticos e consultas SQL |

## Como era o ciclo de trabalho

1. **Eu descrevia a necessidade** com a linguagem do dia a dia. Por exemplo: "quero registrar só no CRM e importar no app".
2. **A IA fazia perguntas e mostrava opções**, com os prós e contras de cada uma.
3. **Eu decidia.**
4. **A IA implementava** e testava.
5. **Eu usava com os meus dados reais** e voltava com o que estava errado ou estranho.
6. Cada rodada virava uma versão nova, registrada no [CHANGELOG](../CHANGELOG.md).

## Decisões em que o meu conhecimento do negócio mudou o resultado

- **Tentativa e contato no mesmo dia são dois registros.** Uma correção da IA juntava "tentativa" e "contato" do mesmo lead no mesmo dia, para evitar duplicata. Eu apontei que "de manhã não atendeu, à tarde atendeu" são dois eventos reais, e a correção foi revertida. Ver [decisão 5](decisoes.md).
- **WhatsApp contado por dia de conversa.** Das três opções apresentadas (por dia, por conversa ou sempre contato), escolhi contar por dia, porque é o que reflete o meu trabalho de verdade.
- **Data de corte na migração.** A ideia de importar do CRM só a partir de uma data, mantendo o que eu já tinha lançado à mão antes, foi minha. Resolveu o problema das duplicatas sem apagar nada.
- **Proposta pela data de criação da tarefa.** Eu crio a tarefa quando envio a proposta e só finalizo depois, então a data certa é a de criação, não a de finalização.
- **Filtro igual ao relatório.** Percebi que a lista de leads mostrava 12 "sem origem" e o relatório mostrava 10. Isso levou a padronizar a definição de "lead trabalhado".

## Como eu garanti que o resultado estava certo

- **Dados reais:** usei o app na minha rotina e comparei com o CRM e com os relatórios que eu já enviava.
- **Reimportação:** importar o mesmo arquivo duas vezes tem que dar "sem mudança" em tudo.
- **SQL contra o app:** as consultas de [`sql/`](sql) recalculam as métricas direto no banco e precisam bater com a tela. Foi assim que apareceu a diferença na regra de SLA.
- **Teste ponta a ponta:** o script [`popular_exemplo.js`](../scripts/popular_exemplo.js) importa os dados fictícios pela própria interface.

## O que eu sei explicar e o que eu consultaria

Sei explicar o fluxo dos dados, o modelo do banco, as regras do ETL, a definição de cada métrica e o porquê de cada decisão. Detalhes de implementação, como a sintaxe exata de uma função em JavaScript, eu consultaria no código ou com a própria IA. Para ajudar nisso, o servidor (`app/servidor.py`) tem docstrings em português explicando cada função.

## Sobre a anonimização

A preparação deste repositório (trocar nomes, gerar os dados fictícios e revisar o que era sensível) também foi feita com a IA, seguindo as minhas instruções: nada que identifique a empresa, os clientes ou valores reais.
