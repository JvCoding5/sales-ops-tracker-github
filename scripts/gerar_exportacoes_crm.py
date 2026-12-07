"""Gera exportações FICTÍCIAS de um CRM (negócios e atividades) no layout usado pelo app.
Uso: python scripts/gerar_exportacoes_crm.py exemplos
"""
import random,datetime as dt,openpyxl,sys,os
random.seed(42)
HOJE=dt.datetime(2026,12,6,18,0)
INI=dt.datetime(2026,9,1,8,0)
NEG_H=['Código do Negócio','Pessoa relacionada','Empresa relacionada','Título do negócio','Usuário responsável','Data de início','Data de conclusão','Data de cadastro','Ultima atualização','Cadastrado por','Valor','Status','Funil','Etapa','Ranking','Descrição','Motivo de perda','Descrição do motivo de perda','Origem do cliente','Produto','Código da Pessoa','Código da Empresa','CPF','CNPJ','Website','Telefone','Celular','WhatsApp','Fax','Ramal','Rádio','E-mail','Facebook','Twitter','LinkedIn','Skype','Instagram','Categoria','País','Estado','Cidade','CEP','Bairro','Rua','Número','Complemento','Setor da Empresa','Congelado']
ATV_H=['Código da atividade','Criado por','Código do Negócio','Negócio relacionado','Código da Pessoa','Pessoa relacionada','Código da Empresa','Empresa relacionada','Data de cadastro','Data de agendamento','Data de atualização','Usuários responsáveis','Usuário que finalizou','Data de finalização','Tipo de atividade','Descrição','Telefone','Celular','Fax','Whatsapp','Ramal','Rádio','E-mail','País','Estado','Cidade','CEP','Bairro','Rua','Número','Complemento','Facebook','Twitter','LinkedIn','Skype','Instagram','Categoria','Setor da Empresa','Origem do cliente']
P1=["Frota","Rota","Via","Roda","Trilha","Estrada","Movi","Pista","Giro","Horizonte","Atlas","Prisma","Vetor","Delta","Norte","Sul","Leste","Oeste","Central"]
P2=["Locações","Rent a Car","Locadora","Mobilidade","Frotas","Veículos","Car Service","Aluguel de Carros"]
CID=[("Belo Horizonte","MG"),("São Paulo","SP"),("Campinas","SP"),("Curitiba","PR"),("Rio de Janeiro","RJ"),("Goiânia","GO"),("Salvador","BA"),("Recife","PE"),("Porto Alegre","RS"),("Uberlândia","MG"),("Florianópolis","SC"),("Vitória","ES")]
NOMES=["Ana","Bruno","Carla","Diego","Eduarda","Felipe","Gabriela","Henrique","Isabela","João Pedro","Karina","Lucas","Mariana","Natália","Otávio","Paula","Rafael","Sofia","Thiago","Vanessa","William","Yasmin"]
SOBR=["Almeida","Barbosa","Cardoso","Duarte","Esteves","Freitas","Gomes","Lima","Martins","Nogueira","Oliveira","Pereira","Ribeiro","Santos","Teixeira","Vieira"]
ORIG=["Indicação","Site","Evento setorial","Formulário","Meta Ads","Parceiro","Indicação","Site",""]
EU="Ana Vendedora | SalesOps"
def rdt(a,b):return a+dt.timedelta(seconds=random.randint(0,int((b-a).total_seconds())))
def hr(d):return d.replace(hour=random.randint(9,17),minute=random.randint(0,59),second=0)
def fone():return f"({random.choice(['11','21','31','41','51','61'])}) 9{random.randint(1000,9999)}-{random.randint(1000,9999)}"
usados=set();neg=[];atv=[];cid_atv=190000000
def nome_emp():
    while True:
        n=f"{random.choice(P1)} {random.choice(P2)}"
        if n not in usados:usados.add(n);return n
MSG_EU=["Oi, {n}, tudo bem? Aqui é a Ana, da SalesOps. Vi que vocês estiveram no evento do setor.","{n}, passando para retomar nossa conversa sobre a formação de preço.","Consegue 20 minutos esta semana para eu te mostrar a solução?","{n}, deixo aqui o link da minha agenda para escolher o melhor horário.","Bom dia, {n}! Conseguiu ver a proposta que enviei?"]
MSG_CLI=["Oi Ana, tudo bem sim!","Pode ser na quinta à tarde.","Ainda não consegui olhar, vejo hoje.","Me manda mais detalhes por aqui, por favor.","Fechado, vou falar com meu sócio."]
def conversa(n,dias):
    L=[]
    for d,resp in dias:
        t=d.replace(hour=random.randint(9,11),minute=random.randint(0,59))
        L.append(f"[{t:%H:%M}, {t:%d/%m/%Y}] {EU}: {random.choice(MSG_EU).format(n=n)}")
        if resp:t2=t+dt.timedelta(minutes=random.randint(5,240));L.append(f"[{t2:%H:%M}, {t2:%d/%m/%Y}] {n} | Cliente: {random.choice(MSG_CLI)}")
    return "\n".join(L)+"\n-------------------------\nAdicionada automaticamente via integração com WhatsApp"
def add_atv(**k):
    global cid_atv;cid_atv+=random.randint(3,900)
    r=dict.fromkeys(ATV_H);r.update({'Código da atividade':cid_atv,'Criado por':'Ana Vendedora','Usuários responsáveis':'Ana Vendedora'});r.update(k);atv.append(r)
cod=46000000
for i in range(46):
    cod+=random.randint(50,4000)
    emp=nome_emp();cid,uf=random.choice(CID);pn=random.choice(NOMES);pes=f"{pn} {random.choice(SOBR)}";orig=random.choice(ORIG)
    inicio=hr(rdt(INI,HOJE-dt.timedelta(days=8)))
    resp="Ana Vendedora" if random.random()<.85 else "Bruno Comercial"
    base={'Código do Negócio':cod,'Pessoa relacionada':pes,'Empresa relacionada':emp,'Título do negócio':emp,'Usuário responsável':resp,'Data de início':inicio.replace(hour=0,minute=0),'Data de cadastro':inicio,'Cadastrado por':'Ana Vendedora','Valor':0.0,'Status':'Em andamento','Funil':'Funil de Prospecção','Etapa':'Contato','Ranking':0,'Origem do cliente':orig,'Código da Pessoa':73000000+i,'Código da Empresa':55000000+i,'WhatsApp':'+55'+fone().replace('(','').replace(')','').replace(' ','').replace('-',''),'Celular':fone(),'E-mail':f"{pn.split()[0].lower()}@exemplo.com.br",'País':'Brasil','Estado':uf,'Cidade':cid,'Categoria':'Cliente novo','Congelado':'Não'}
    ctx=dict(neg_cod=cod,neg_tit=emp,emp=emp,pes=pes)
    A=lambda **k:add_atv(**{'Código do Negócio':cod,'Negócio relacionado':emp,'Pessoa relacionada':pes,'Empresa relacionada':emp,'Origem do cliente':orig,**k})
    t=inicio+dt.timedelta(days=random.randint(0,3));last=t
    # conversas de WhatsApp salvas (1 ou 2), cada uma com vários dias
    for _ in range(random.randint(1,2)):
        dias=[];d=t
        for _ in range(random.randint(1,4)):
            d=d+dt.timedelta(days=random.randint(1,6))
            if d>HOJE:break
            dias.append((d,random.random()<.42))
        if not dias:break
        salvo=hr(dias[-1][0]+dt.timedelta(days=random.randint(0,2)));salvo=min(salvo,HOJE)
        A(**{'Tipo de atividade':'WhatsApp','Data de cadastro':salvo,'Data de agendamento':salvo,'Data de atualização':salvo,'Data de finalização':salvo,'Usuário que finalizou':'Ana Vendedora','Descrição':conversa(pn,dias)})
        t=dias[-1][0];last=max(last,t)
    # ligações: atendidas (finalizadas) ou não atendidas (vencidas sem finalizar)
    for _ in range(random.randint(0,3)):
        d=hr(rdt(inicio,min(HOJE,inicio+dt.timedelta(days=40))));at=random.random()<.4
        A(**{'Tipo de atividade':'Ligação','Data de cadastro':d,'Data de agendamento':d,'Data de atualização':d,'Data de finalização':d if at else None,'Usuário que finalizou':'Ana Vendedora' if at else None,'Descrição':'Ligação'})
        last=max(last,d)
    st='Em andamento'
    if random.random()<.4:
        r=hr(last+dt.timedelta(days=random.randint(2,8)))
        if r<HOJE:
            A(**{'Tipo de atividade':'Reunião','Data de cadastro':r-dt.timedelta(days=2),'Data de agendamento':r,'Data de atualização':r,'Data de finalização':r,'Usuário que finalizou':'Ana Vendedora','Descrição':'Apresentação online'})
            base.update({'Funil':'Funil de Vendas','Etapa':'Apresentação'})
            if random.random()<.65:
                p=hr(r+dt.timedelta(days=random.randint(1,5)))
                if p<HOJE:
                    base['Valor']=float(random.choice([380,450,520,690,840,990,1250,1580,2100]));base['Etapa']='Proposta'
                    A(**{'Tipo de atividade':'Proposta','Data de cadastro':p,'Data de agendamento':p+dt.timedelta(days=5),'Data de atualização':p,'Data de finalização':p+dt.timedelta(hours=2),'Usuário que finalizou':'Ana Vendedora','Descrição':'Proposta enviada'})
                    g=random.random()
                    if g<.45:
                        c=hr(p+dt.timedelta(days=random.randint(4,15)))
                        if c<HOJE:st='Ganho';base.update({'Data de conclusão':c,'Etapa':'Fechamento'})
                    elif g<.65:
                        st='Perdido';base.update({'Data de conclusão':hr(p+dt.timedelta(days=random.randint(5,20))),'Motivo de perda':random.choice(['Preço','Sem retorno','Escolheu concorrente'])})
        else:
            A(**{'Tipo de atividade':'Reunião','Data de cadastro':HOJE-dt.timedelta(days=1),'Data de agendamento':r,'Data de atualização':HOJE-dt.timedelta(days=1),'Descrição':'Apresentação agendada'})
    if random.random()<.25:
        d=hr(rdt(inicio,HOJE));A(**{'Tipo de atividade':'Nota','Data de cadastro':d,'Data de atualização':d,'Descrição':'Lead pediu contato depois do fechamento do trimestre.'})
    if random.random()<.2:
        d=hr(HOJE+dt.timedelta(days=random.randint(1,6)));A(**{'Tipo de atividade':'Ligação','Data de cadastro':HOJE-dt.timedelta(days=1),'Data de agendamento':d,'Data de atualização':HOJE-dt.timedelta(days=1),'Descrição':'Retomar contato'})
    base['Status']=st;base['Ultima atualização']=max(last,base.get('Data de conclusão') or last)
    if st!='Ganho' and base['Data de conclusão'] if 'Data de conclusão' in base else False:pass
    neg.append(base)
# carteira (funil de pós-venda): clientes já ativos
for i in range(6):
    cod+=random.randint(50,4000);emp=nome_emp();cid,uf=random.choice(CID);pes=f"{random.choice(NOMES)} {random.choice(SOBR)}"
    ini=dt.datetime(2026,random.randint(3,8),random.randint(1,28))
    neg.append({'Código do Negócio':cod,'Pessoa relacionada':pes,'Empresa relacionada':emp,'Título do negócio':emp,'Usuário responsável':'Ana Vendedora','Data de início':ini,'Data de cadastro':ini,'Ultima atualização':ini,'Cadastrado por':'Ana Vendedora','Valor':float(random.choice([450,690,990,1580,2400])),'Status':'Em andamento','Funil':'Funil de Pós-Vendas','Etapa':random.choice(['Ativo','Ativo','Ativo','Em implantação']),'Ranking':0,'Origem do cliente':random.choice(ORIG[:6]),'País':'Brasil','Estado':uf,'Cidade':cid,'Congelado':'Não','E-mail':'financeiro@exemplo.com.br'})
def salvar(path,H,rows):
    wb=openpyxl.Workbook();ws=wb.active;ws.title="Sheet0";ws.append(H)
    for r in rows:ws.append([r.get(h) for h in H])
    wb.save(path)
out=sys.argv[1];os.makedirs(out,exist_ok=True)
salvar(os.path.join(out,"crm_negocios_exemplo.xlsx"),NEG_H,neg)
salvar(os.path.join(out,"crm_atividades_exemplo.xlsx"),ATV_H,atv)
from collections import Counter
print(len(neg),"negócios",Counter(n['Status'] for n in neg),len(atv),"atividades",Counter(a['Tipo de atividade'] for a in atv))
