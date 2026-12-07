# Dados de exemplo (fictícios)

| Arquivo | O que é |
|---|---|
| `crm_negocios_exemplo.xlsx` | Exportação de **negócios** no layout do CRM (48 colunas): 46 negócios de venda e 6 da carteira de pós-venda |
| `crm_atividades_exemplo.xlsx` | Exportação de **atividades** (39 colunas): ligações, conversas de WhatsApp salvas, reuniões, propostas e notas |
| `salesops_exemplo.db` | Banco SQLite já populado: as duas planilhas importadas pelo próprio app, mais pré-qualificações, chamados, implantações e metas |

Tudo foi gerado por [`../scripts/gerar_exportacoes_crm.py`](../scripts/gerar_exportacoes_crm.py) (semente fixa) e [`../scripts/popular_exemplo.js`](../scripts/popular_exemplo.js). Nomes de empresas, pessoas, telefones (`(xx) 9xxxx-xxxx` aleatórios) e e-mails (`@exemplo.com.br`) são inventados.

Para abrir o app com esse banco:

```bash
mkdir dados && cp exemplos/salesops_exemplo.db dados/salesops.db
python app/servidor.py
```
