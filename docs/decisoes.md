# Decisões de negócio nas regras de dados

Cada regra abaixo foi decidida com o usuário do app (o vendedor) ao longo das versões, quase sempre a partir de um número que "não batia". Os registros seguem um formato curto de ADR: contexto, decisão e consequência.

### 1. Contato realizado ≠ tentativa

- **Contexto:** a meta era de "contatos", mas ligar dez vezes para alguém que não atende não é contato.
- **Decisão:** são dois tipos de registro. Só `contato` conta na meta. A `tentativa` aparece como esforço (taxa de resposta e tentativas por resposta).
- **Consequência:** o relatório mostra o volume de trabalho sem inflar o resultado.

### 2. O CRM vira a fonte única

- **Contexto:** cada contato era digitado no CRM e de novo no app. Os números divergiam e o retrabalho tomava tempo.
- **Decisão:** a rotina é registrada só no CRM, e o app importa. O lançamento manual continua como plano B.
- **Consequência:** a importação precisa ser idempotente e evitar duplicatas com o que já foi lançado à mão. Ver [etl-crm.md](etl-crm.md).

### 3. Data de corte na migração

- **Contexto:** reimportar o período que já tinha sido lançado à mão duplicaria parte dos registros, porque o mesmo contato estava registrado com canais diferentes nos dois lados.
- **Decisão:** o campo "Importar registros a partir de" define que antes da data vale o manual e depois vale o CRM. Antes de decidir, uma simulação listou os 57 registros que entrariam, marcando os que coincidiam com lançamentos manuais.
- **Consequência:** o histórico fica íntegro, e a prévia sempre diz quantos itens ficaram de fora.

### 4. WhatsApp contado por dia de conversa

- **Contexto:** a conversa salva no CRM vira uma atividade já finalizada, com respostas ou sem.
- **Decisão:** cada dia em que o vendedor escreveu vira um registro: contato se o cliente também escreveu no dia, tentativa se não. Foram comparadas três opções: por dia, por conversa e "sempre contato".
- **Consequência:** a métrica fica fiel. Só não é possível saber quem falou numa conversa só com áudio.

### 5. Tentativa e contato no mesmo dia são dois registros

- **Contexto:** uma correção chegou a juntar "tentativa" e "contato" do mesmo lead, dia e canal num só registro. O usuário apontou: "de manhã não atendeu, à tarde atendeu" são dois eventos reais.
- **Decisão:** a deduplicação com o lançamento manual exige o **mesmo tipo**. A correção foi revertida.
- **Consequência:** foi aceito o risco de duplicar no período de transição, que a data de corte cobre.

### 6. Datas que definem o mês

| Registro | Data usada | Motivo |
|---|---|---|
| Contato por ligação ou e-mail | Finalização | Quando a ligação foi atendida |
| Tentativa | Prazo da tarefa | Quando a tentativa deveria ter acontecido |
| Proposta | **Criação** da tarefa | O vendedor cria a tarefa quando envia a proposta e finaliza depois |
| Contrato | Conclusão do negócio | Data do fechamento |
| Implantação | **Finalização** | A meta de participação conta as implantações concluídas |

### 7. Mensalidade da proposta congelada

- **Contexto:** o valor do negócio no CRM muda durante a negociação (desconto).
- **Decisão:** a proposta pega o valor do negócio na primeira importação com valor e não muda mais.
- **Consequência:** o histórico mostra o que foi de fato proposto. A proposta continua no lead, mas saiu do Demonstrativo a pedido do usuário.

### 8. Fuso horário

- **Contexto:** a biblioteca de leitura de Excel devolve a hora da célula como UTC. Em Brasília (UTC−3), uma atividade às 01:30 ia para o dia anterior.
- **Decisão:** toda data de célula é convertida para a hora local de parede antes de virar dia. Os testes rodam com o fuso de São Paulo.
- **Consequência:** o bug não aparecia nos testes iniciais, que rodavam em UTC. Desde então os testes forçam o fuso.

### 9. Filtro da lista igual à regra do relatório

- **Contexto:** a lista de leads filtrada por novembro mostrava 12 "sem origem", e o relatório mostrava 10.
- **Decisão:** o filtro de período ganhou três modos: entrada, interação (inclui tentativa) e **trabalhados** (a mesma regra do relatório). As contagens das origens também passaram a seguir os outros filtros.
- **Consequência:** a lista e o relatório batem, conferido em outubro e novembro.

### 10. Comparação com o mês anterior honesta

- **Contexto:** no primeiro mês de uso, tudo aparecia como "+100% vs mês anterior".
- **Decisão:** sem histórico, o app mostra "1º mês com registros" em vez da variação.
- **Consequência:** nenhum número enganoso chega ao gestor.
