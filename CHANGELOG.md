# Histórico de versões

```text
SALESOPS - HISTÓRICO DE VERSÕES
=================================
Histórico das versões do app, do mais recente para o mais antigo. Nomes de empresa e do CRM foram anonimizados.

3.38 (01/12/2026) - Propostas fora do demonstrativo
  - "Propostas enviadas" saiu do Demonstrativo (tela, PDF e Excel): cartão, funil, lista,
    seção do PDF, aba e linha de mensalidade do Excel. As propostas continuam registradas no
    lead e continuam vindo da importação do CRM.

3.37 (25/11/2026) - Proposta na data de criação da tarefa
  - Importar atividades do CRM: a proposta continua precisando estar finalizada, mas entra
    como "Proposta enviada" na data em que a tarefa foi criada (Data de cadastro), e não mais na
    data da finalização.

3.36 (25/11/2026) - Quantidades do filtro de origem seguem os outros filtros
  - Na lista de Leads, os números ao lado de cada origem (e "Todas as origens") agora contam só
    os leads do responsável, período e busca escolhidos, e batem com a lista e com o "exportar".
  - "exportar" volta a mostrar o aviso "Salvo em ..." com o botão "Abrir pasta"
    (exportacoes\Leads\<mês>).

3.35 (25/11/2026) - Exportar a lista de leads filtrada
  - Na lista de Leads, o link "exportar" (ao lado da contagem) baixa os leads que estão na tela,
    respeitando responsável, origem, período e busca, no mesmo modelo da importação de Leads.
    O arquivo vai para exportacoes\Leads, com os filtros no nome.

3.34 (25/11/2026) - Filtro de período dos leads igual ao relatório
  - "Datas: interação" agora mostra os leads que tiveram qualquer registro no período
    (inclusive sem resposta), e não só os que tiveram a última interação no período.
  - Nova opção "Datas: trabalhados": leads com contato, reunião, proposta, implantação ou
    contrato no período. É a mesma regra de "Leads trabalhados por origem" do relatório, então
    os números batem (conferido em outubro e novembro).

3.33 (25/11/2026) - Implantação com início e finalização; filtros na lista de leads
  - Implantação agora tem data de início e de finalização. Sem finalização ela fica "em
    andamento" e é concluída depois pelo botão "Concluir implantação" no histórico do lead.
  - Só implantação concluída conta para a meta, no mês da finalização.
  - Demonstrativo (tela, PDF e Excel) e Relatório de suporte (PDF e Excel) mostram início,
    finalização e duração em dias, e a lista das implantações em andamento.
  - Lista de leads: filtro por origem e por período, por data de entrada do lead (início do
    negócio no CRM, data do contato ou cadastro) ou pela última interação.
  - Corrigido: o botão "Proposta" no lead aparecia como "undefinedProposta enviada".

3.32 (25/11/2026) - Importar do CRM a partir de uma data
  - Importar do CRM ganhou o campo "Importar registros a partir de" (padrão 25/11/2026,
    fica guardado). Contatos, tentativas, reuniões, propostas e contratos com data anterior não
    entram: antes dessa data vale o que foi lançado à mão. Leads e etapas são atualizados
    normalmente. A prévia mostra quantos itens ficaram de fora por serem anteriores.

3.31 (25/11/2026) - Tentativa e contato no mesmo dia
  - Volta a regra anterior: a importação só deixa de fora o que já foi lançado à mão com o
    mesmo lead, dia, tipo e canal. Uma tentativa sem resposta e um contato realizado no mesmo
    dia são dois registros (ex.: não atendeu de manhã, atendeu à tarde).

3.30 (25/11/2026) - Correções na importação do CRM
  - Datas e horas das atividades lidas no horário de Brasília: uma atividade finalizada entre
    0h e 3h ia para o dia anterior, e o prazo das tarefas "vencia" 3 horas antes.
  - Proposta de lead com vários negócios usa o valor do próprio negócio da atividade.

3.29 (25/11/2026) - Propostas enviadas e contratos vindos do CRM
  - Novo tipo de registro "Proposta enviada" (lead, demonstrativo na tela, PDF e Excel), com
    mensalidade proposta opcional.
  - Importar atividades do CRM: proposta finalizada vira "Proposta enviada" na data da
    finalização, com a mensalidade = valor do negócio no CRM (importe os Negócios antes).
    Depois de gravada com valor, a mensalidade da proposta não muda mais.
  - Importar negócios do CRM: negócio com status Ganho vira "Contrato efetivado" (data de
    conclusão, mensalidade = valor do negócio) e a empresa entra na carteira de clientes.
    Ganho com valor R$ 0 não vira contrato (aviso na prévia). Contrato já lançado à mão para o
    lead não é duplicado.
  - Vários negócios da mesma empresa no mesmo lead: o app guarda todos os códigos e usa o
    negócio atualizado por último; importar de novo não fica alternando a etapa.

3.28 (25/11/2026) - Importar atividades do CRM
  - Importar > Importar do CRM agora aceita a exportação de Atividades (Mais opções >
    Exportar atividades). Cada atividade vira registro do demonstrativo, ligada ao lead pelo
    código do negócio (importe os Negócios antes).
  - Ligação, e-mail ou WhatsApp finalizado = contato realizado. Agendado, não finalizado e com
    prazo vencido = contato sem resposta (tentativa). Prazo no futuro não entra.
  - WhatsApp com a conversa salva: cada dia em que você mandou mensagem vira um registro
    naquele dia; contato se o cliente também escreveu no dia, tentativa se só você escreveu.
  - Reunião/Visita finalizada = reunião. Notas e propostas não entram.
  - Importar de novo não duplica: atualiza o que mudou no CRM. Registro já lançado à mão
    (mesmo lead, dia, tipo e canal) não é repetido. O lançamento manual continua disponível.

3.27 (12/11/2026) - Data da tentativa sem resposta
  - Botão "Sem resposta" ganhou o campo Data (hoje é o padrão), para lançar tentativas feitas em
    dias anteriores. Datas no futuro não são aceitas.

3.26 (06/11/2026) - Cópia no SQL Server
  - Ferramentas > SQL Server: copia os dados do app para um banco no SQL Server do computador
    (autenticação do Windows), para consultar no SSMS ou no Power BI. O app continua gravando
    no próprio banco; a cópia é só para leitura e é atualizada no botão "Sincronizar agora".
  - Tabelas copiadas: empresas, leads, registros, clientes, chamados, metas e importacoes, mais
    lead_resumo, lead_pessoas e lead_respostas_pq (dados dos leads em colunas) e _sincronizacao.
  - Precisa do componente pyodbc; se faltar, o app oferece instalar com um clique.

3.25 (05/11/2026) - Pessoa de cada contato
  - Cada lead tem uma lista de pessoas (nome, cargo, telefone, e-mail), em Dados do lead.
    O contato principal entra nela sozinho; dá para adicionar pessoas e trocar o principal.
  - Ao registrar Contato, Sem resposta ou Reunião, escolha com quem foi (vem preenchido com o
    contato principal; "+ Nova pessoa" cadastra na hora). Opcional.
  - A pessoa aparece nos registros do lead, na lista do Demonstrativo e no PDF e Excel do
    Demonstrativo. Na importação de registros, a coluna Contato vira a pessoa do registro.

3.24 (05/11/2026) - Relatório de suporte: "em aberto" do mês certo
  - Em um mês que já passou, "Em aberto" passa a mostrar só os chamados abertos até o fim daquele
    mês que ainda não tinham solução naquela data. Um chamado aberto em novembro não aparece mais
    no relatório de outubro (tela, PDF e Excel). No mês atual continua "Em aberto agora".

3.23 (02/11/2026) - Navegação nova
  - Menu por tarefa: Hoje, Leads, Clientes, Suporte, Empresas, Dashboard e Demonstrativo.
    Importar, Lixeira, Exportações e Backups ficam juntos em "Ferramentas", no rodapé do menu.
  - Nova tela Hoje (tela inicial): ritmo da meta do mês e leads para retomar (sem resposta,
    sem contato há mais tempo e ainda sem registro), com um clique para abrir o lead.
  - Clientes ganhou lugar no menu, como tela: carteira, cadastro, chamados do cliente e link
    para a empresa.
  - Cada tela tem endereço: F5 mantém onde você estava e o botão Voltar funciona.
  - A lista de leads aparece só em Leads; as outras telas usam a largura toda.
  - Empresas abre só com as que têm vínculo e avisa as possíveis duplicadas, com opção de juntar.
  - Mesmos nomes em todas as telas (Relatório PDF / Relatório Excel); classificação sem MQL/SQL.
  - Sem registros no mês anterior, o app mostra "1º mês com registros" em vez de comparar com zero.

3.22 (01/11/2026) - Funil editável no lead
  - Dados do lead: novo campo Funil para trocar o funil de cada lead.
  - Leads com funil do CRM que o app não conhece (ex.: "Funil de Evento") mostram um aviso
    para escolher o funil certo. Reimportar o CRM não desfaz o funil escolhido no app.

3.21 (01/11/2026) - Relatório de suporte revisado e receita com a carteira
  - Relatório de suporte (PDF e Excel) no mesmo visual dos outros relatórios, com SLA do mês por
    prioridade, clientes com mais chamados, frases de resumo e a coluna SLA em cada chamado.
    Tempo médio com a mediana ("metade em até…"). Sem histórico, não compara com zero.
  - Excel do suporte: abas Resumo, Clientes e chamados, com minutos em número, SLA e filtro.
  - Receita contratada (Dashboard e Relatório de desempenho): passa a contar os clientes ativos da
    carteira pelo mês de início, além dos contratos lançados (sem contar a mesma empresa duas vezes),
    e mostra a carteira ativa em R$/mês. As metas do contrato continuam só com os lançamentos.
  - Excel do Relatório de desempenho com o funil do mês, igual ao PDF.

3.20 (01/11/2026) - Carteira de clientes do pós-venda
  - Importar → CRM (Negócios): negócios do Funil de Pós-Vendas viram clientes, com mensalidade,
    etapa (Set-up, Treinamento, Suporte, Relacionamento), início, responsável e situação.
    Etapa "Cancelou" entra como cliente cancelado. Cliente ativo com mensalidade R$ 0 não é importado.
  - Suporte > Clientes: resumo da carteira (clientes ativos, R$/mês, ticket médio, cancelados),
    busca e filtros por situação e etapa, e os novos campos no cadastro.
  - Empresas: a situação agora é Cliente, Lead, Ex-cliente ou Sem vínculo (não existe mais
    "Lead e cliente"). 

3.19 (01/11/2026) - Relatório de desempenho revisado
  - PDF "Relatório PDF" do Dashboard com o mesmo visual do Demonstrativo (fonte, verde da marca,
    tabelas mais limpas, rodapé "Página i de n").
  - Frase de resumo para o gestor: metas batidas, abaixo da meta e quanto de variável ficou em aberto.
  - Tabela de metas: barra de atingimento com o % ao lado; no mês em andamento mostra a projeção.
  - Funil do mês: leads trabalhados no mês (contato, reunião ou contrato), quantos tiveram reunião
    e quantos fecharam contrato no próprio mês (antes era a janela dos últimos 90 dias). Avisa quando
    um contrato fechou sem reunião registrada antes.
  - Gráfico de receita só com os meses que têm registros (aparece a partir de 3 meses).
  - Números conferidos com o banco: todos batem.
  - Legendas do relatório enxugadas: menos textos de apoio, só o que ajuda a ler o número.

3.18 (01/11/2026) - Origem "CRM"
  - Nova origem de lead "CRM" no cadastro, nos modelos e nas importações.
    Na importação do CRM, uma origem escrita com o nome do CRM também vira "CRM".

3.17 (22/10/2026) - Importação do CRM não apaga dados
  - Na importação de negócios do CRM, células vazias (Funil, Etapa, Responsável) não apagam mais
    o que já está no app. Nas outras importações isso já era assim.

3.16 (22/10/2026) - Origem do lead
  - PDF do Demonstrativo: no gráfico "Leads trabalhados por origem" o número não sai mais do quadro.
  - Lista de leads: aviso "N sem origem" (clique para ver só eles) e botão para baixar a planilha
    desses leads; preencha a coluna Origem e importe em Leads (a prévia mostra o que vai mudar).
  - Importação de Leads passa a preencher a origem de leads e empresas que ainda não têm.
  - CRM: a origem é lida de "Origem do cliente" (ou "Origem"/"Origem do negócio") e encaixada
    na lista do app (Facebook/Instagram → Meta Ads, Google Ads → Anúncios, Indicação…). O que não se
    encaixa vira "Outro" e o texto original fica nas Observações da empresa.

3.15 (22/10/2026) - Importação com prévia e histórico
  - Antes de gravar, o app mostra o que cada linha vai fazer: Novo, Atualizado (com o antes → depois
    de cada campo), Sem mudança, Já existia ou Com erro. Dá para desmarcar linhas e filtrar.
  - Vale para todas as importações: CRM (empresas e negócios), Leads, Empresas, Registros,
    Clientes e Chamados.
  - Tela de importação nova: passo a passo, arrastar e soltar a planilha, resumo em números.
  - Histórico: cada importação fica registrada (data, arquivo, o que entrou e o que mudou) e pode ser
    reaberta pelo botão "Histórico". O resumo também pode ser baixado em Excel
    (exportacoes\Importacoes).

3.14 (19/10/2026) - Dashboard sem "sem resposta"
  - O cartão de Contatos realizados do Dashboard não mostra mais "+N sem resposta".
    Os contatos sem resposta continuam no Demonstrativo (tela, PDF e Excel).

3.13 (19/10/2026) - Origem "Meta Ads"
  - Nova origem de lead "Meta Ads" no cadastro, nas planilhas modelo e nas importações.

3.12 (19/10/2026) - Ajuste visual nos registros do lead
  - A etiqueta "Contato sem resposta" não invade mais a coluna ao lado na lista de registros.

3.11 (19/10/2026) - Filtros nos chamados
  - Suporte > Chamados: busca por texto (descrição, cliente, pessoa ou solução) e filtros por
    cliente, origem e prioridade. Valem para a aba escolhida (Abertos no mês, Em aberto, Resolvidos).

3.10 (19/10/2026) - Logo do app
  - O ícone do app (aba do navegador, menu lateral e atalho) passou a ser o logo do app.

3.9 (19/10/2026) - Visual verde e ícone do app
  - Cores da interface no verde do app (botões, links, menu, gráficos e barras), nos temas claro e escuro.
  - Ícone novo do app: aparece na aba do navegador, no menu lateral e no atalho "Abrir SalesOps".
  - Endereço com nome: http://salesops.localhost:8765 (o antigo continua funcionando).
  - Nome da aba: "SalesOps · Comercial".
  - Taxa de resposta do Esforço de contato passou a ser por tentativa; funil do Resumo visual redesenhado;
    correção do total de leads no gráfico de origem.

3.8 (16/10/2026) - Contatos sem resposta
  - Novo botão "Sem resposta" na ficha do lead: escolha o canal e pronto (um clique).
  - Campo Canal (Ligação, WhatsApp, E-mail, LinkedIn) nos contatos.
  - Contatos sem resposta não contam na meta de contatos realizados.
  - Demonstrativo (tela, PDF e Excel) mostra o esforço de contato: tentativas, leads
    abordados, quantos responderam e a taxa de resposta, além de uma tabela por lead.
  - Também dá para lançar "Contato sem resposta" no lançamento avulso e na importação.

3.7 (16/10/2026) - Implantação sempre no Pós-venda
  - Ao lançar uma implantação, o funil vira "Pós-venda" automaticamente e não pode ser trocado.
  - Vale também para a importação e para implantações já lançadas.

3.6 (16/10/2026) - Gráficos no Demonstrativo em PDF
  - Nova última página "Resumo visual": evolução dos últimos 6 meses, funil do mês,
    leads por origem, atividade por semana e score de qualificação.
  - Cada gráfico traz uma frase de leitura para o gestor.
  - As demais páginas continuam como antes.

3.5 (09/10/2026) - Fotos nos chamados e sugestões
  - Até 10 fotos por chamado ou sugestão: botão "Adicionar fotos" ou colar um print (Ctrl+V).
  - Fotos grandes são reduzidas automaticamente; ficam guardadas no banco e entram nos backups.
  - Miniaturas no formulário e nas sugestões; clique para ver em tela cheia.

3.4 (09/10/2026) - Sugestões de melhoria
  - Nova origem de chamado "Sugestão de melhoria".
  - Suporte > aba "Sugestões de melhoria": descrição, data, empresa e quem pediu,
    com busca, filtro por empresa, período e situação.
  - Situação de cada sugestão: Nova, Em análise, Aprovada, Implementada ou Descartada.
  - Sugestões não contam no SLA, nos indicadores de chamados nem nos relatórios de suporte.

3.3 (08/10/2026) - Organização da pasta
  - Documentação técnica, este histórico e os exemplos de relatórios ficam na pasta "Documentação".
  - Exportações organizadas por mês: exportacoes\<tipo>\AAAA-MM\.
  - Gerar o mesmo relatório de novo substitui o anterior (se estiver aberto no Excel, salva como "(2)").
  - Cópias repetidas antigas ("(2)", "(3)"...) apagadas; fica só a mais recente.
  - Fontes que não eram mais usadas removidas.
  - Tudo o que a arrumação automática faz fica anotado em dados\organizacao.log.

3.2 (08/10/2026) - Correções de severidade baixa
  - Validações: metas sem números negativos, valor máximo de R$ 10 milhões, sem datas futuras,
    resolução não pode vir antes da abertura, CNPJ conferido pelos dígitos.
  - Importação: a mesma empresa nova pode aparecer em várias linhas; aviso antes de renomear
    empresa pelo CNPJ; mensagem clara para arquivo que não é .xlsx.
  - Horários gravados em UTC; lixeira mostra horário local; contraste do tema escuro corrigido.
  - Código sem uso removido.

3.1 (08/10/2026) - Correções de severidade média
  - Dias úteis descontam feriados nacionais; projeção igual no dashboard e no contrato.
  - Meta de contatos: no máximo 1 contato por lead por dia.
  - Contrato exige valor mensal; renomear empresa atualiza chamados e registros.
  - CRM vem filtrado em "só os meus"; observações não são apagadas ao reimportar.
  - Backup automático antes de atualizar; erros anotados em dados\erros.log.

3.0 (08/10/2026) - Correções de severidade alta
  - Proteção contra sites maliciosos (DNS rebinding).
  - Duas janelas abertas não apagam o que a outra salvou; nada se perde ao recarregar.
  - Importação "tudo ou nada"; clique duplo não duplica; "4.170" lido como 4.170;
    datas impossíveis recusadas; aba Empresas rápida com muitos cadastros.

2.9 (08/10/2026) - Visual Data Insights
  - Nova interface (azul, Inter Tight, cartões com sombra, tema escuro refeito).
  - Exportações continuam no padrão verde SalesOps.

2.8 e anteriores
  - 2.8 Lead sem empresa; origens Evento setorial e Parceiro.
  - 2.7 Menu lateral recolhível. 2.6 Menu lateral e tema escuro.
  - 2.5 Chamado ligado à empresa. 2.4 Importar do CRM e validação estrita dos modelos.
  - 2.3 Atualização automática. 2.0 Metas do contrato e remuneração variável.
  - 1.x Pré-Qualificação, Diagnóstico, Demonstrativo, Suporte, Empresas, Dashboard e relatórios.
```
