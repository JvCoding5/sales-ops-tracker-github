// Popula o app com dados FICTÍCIOS: importa as exportações de exemplo do CRM e completa o que não vem do CRM.
// Uso: com o app rodando (python app/servidor.py) e o banco vazio, na raiz do repositório:
//   npm i playwright && node scripts/popular_exemplo.js
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch({});const ctx=await b.newContext({timezoneId:'America/Sao_Paulo',viewport:{width:1440,height:950}});const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://salesops.localhost:8765/#/hoje');await p.waitForFunction(()=>typeof S!=="undefined"&&S.rotaOk);
await p.evaluate(()=>{localStorage.setItem('pf-ag-corte','2026-09-01');localStorage.setItem('pf-nome','Ana Vendedora')});
async function imp(f){await p.evaluate(()=>importHub("crm"));await p.setInputFiles('#imp-arq',f);await p.waitForFunction(()=>S.imp&&(S.imp.sim||S.imp.erroGeral),null,{timeout:90000});
 const i=await p.evaluate(()=>{const c={};(S.imp.sim||[]).forEach(r=>c[r.acao]=(c[r.acao]||0)+1);return {c,nota:S.imp.nota,eg:S.imp.erroGeral,err:(S.imp.erros||[]).length}});console.log(f.split('/').pop(),JSON.stringify(i));
 if(!i.eg){await p.click('[data-act="impgo"]');await p.waitForFunction(()=>S.imp&&S.imp.feito,null,{timeout:90000});await p.waitForTimeout(500)}}
await imp('exemplos/crm_negocios_exemplo.xlsx');await imp('exemplos/crm_atividades_exemplo.xlsx');
await p.evaluate(()=>$("#modal").innerHTML="");
const r=await p.evaluate(async()=>{
 let seed=7;const rnd=()=>{seed=(seed*16807)%2147483647;return (seed-1)/2147483646};const pick=a=>a[Math.floor(rnd()*a.length)];
 const L=Object.values(S.leads);
 // pré-qualificação em parte dos leads
 L.forEach((l,ix)=>{if(rnd()<.55){const pq={};const dia=leadEntrada(l)||today();QS.forEach(i=>{if(rnd()<.85){if(i.text)pq[i.k]={nota:"Resposta de exemplo",em:dia};else if(i.o)pq[i.k]={r:pick(i.o)[0],em:dia}}});l.pq=pq}
  if(!l.cargo)l.cargo=pick(CARGOS)});
 await api("POST","/api/lote",{leads:L.map(leadPayload)});
 // implantações dos clientes que fecharam
 const contratos=Object.values(S.regs).filter(x=>x.tipo==="contrato");
 for(const c of contratos){const ini=c.data;const d=new Date(ini+"T12:00");d.setDate(d.getDate()+Math.round(8+rnd()*20));const fim=d.toISOString().slice(0,10);
  const conc=fim<=today();const id="impl"+c.id;const r={id,leadId:c.leadId,empresaId:c.empresaId,empresa:c.empresa,tipo:conc?"implantacao":IMPL_AND,data:conc?fim:ini,inicio:ini,funil:"Pós-venda",canal:null,pessoa:"",obs:"Implantação de exemplo",valor:null,criadoEm:new Date().toISOString()};await api("PUT","/api/registros/"+id,r)}
 // chamados de suporte para os clientes da carteira
 await recarregar();const cls=Object.values(S.clientes);const desc=["Dúvida sobre o cálculo de uma cotação","Pedido de treinamento para equipe nova","Erro ao exportar relatório","Ajuste de parâmetro de custo","Sugestão de novo filtro no painel"];
 let n=0;for(let k=0;k<42;k++){const c=pick(cls);if(!c)break;const d=new Date(2026,8,1+Math.floor(rnd()*95),8+Math.floor(rnd()*9),Math.floor(rnd()*60));if(d>new Date(2026,11,6))continue;
  const ab=d.toISOString().slice(0,16);const pr=pick(["Baixa","Média","Média","Alta","Crítica"]);const h=pr==="Crítica"?1+rnd()*5:pr==="Alta"?2+rnd()*10:3+rnd()*40;const res=rnd()<.9?new Date(d.getTime()+h*36e5):null;
  const o=pick(ORIGENS_SUP.map(x=>x[0]));const id="ch"+k;await api("PUT","/api/chamados/"+id,{id,clienteId:c.id,empresaId:c.empresaId||null,empresa:c.empresa,solicitante:pick(["Financeiro","Operações","Comercial"]),origem:o,prioridade:pr,canal:pick(CANAIS_SUP),abertoEm:ab,resolvidoEm:res&&res<new Date(2026,11,6,18)?res.toISOString().slice(0,16):null,descricao:pick(desc),solucao:"Resolvido no atendimento",situacao:o==="Sugestão de melhoria"?"Nova":null});n++}
 // metas mensais
 for(const m of ["2026-09","2026-10","2026-11","2026-12"])await api("PUT","/api/metas/"+m,{mes:m,contatos:30,reunioes:6,contratos:2,valor:2000,implantacoes_total:4});
 await recarregar();
 const c={};Object.values(S.regs).forEach(x=>c[x.tipo]=(c[x.tipo]||0)+1);
 return {leads:Object.keys(S.leads).length,clientes:Object.keys(S.clientes).length,empresas:Object.keys(S.empresas).length,chamados:Object.keys(S.chamados).length,regs:c,ch:n}});
console.log(JSON.stringify(r));console.log('errs',JSON.stringify(errs));await b.close()})();
