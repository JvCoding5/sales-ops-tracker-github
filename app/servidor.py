# -*- coding: utf-8 -*-
r"""
SalesOps - servidor local (back-end).

Roda só no computador do usuário (endereço salesops.localhost:8765, que aponta para 127.0.0.1),
sem internet e sem dependências além da biblioteca padrão do Python.

Responsabilidades:
  - criar e migrar o banco SQLite (dados/salesops.db);
  - expor uma API em JSON para a interface (app/web/index.html);
  - validar tudo antes de gravar e gravar importações numa transação única;
  - proteger os dados: backup diário, lixeira e controle de versão por linha;
  - salvar os relatórios gerados no navegador e copiar o banco para o SQL Server.

As regras de negócio do ETL e o cálculo das métricas ficam na interface (index.html);
este arquivo valida e guarda.

Mapa do arquivo:
  1. Configuração e utilitários ......... caminhos, horários, conexão
  2. Banco: criação e migração .......... criar_banco
  3. Backups ............................ fazer_backup, backup_antes_de_atualizar
  4. Validação e gravação ............... salvar_*, gravar_lote, salvar_importacao
  5. Exclusão segura e lixeira .......... checar_exclusao, mover_para_lixeira, restaurar_da_lixeira
  6. Arquivos exportados ................ destino_exportacao, organizar_pasta
  7. API HTTP ........................... class Handler (do_GET, do_PUT, do_DELETE, do_POST)
  8. Cópia para o SQL Server ............ sqlserver_*
  9. Inicialização e atualização ........ criar_atalho, main

Pastas usadas, todas dentro da pasta SalesOps:
  dados\salesops.db              banco de dados SQLite
  backups\                       cópia diária automática do banco (guarda as 30 últimas)
  exportacoes\<tipo>\<AAAA-MM>\  relatórios .xlsx e .pdf gerados pelo app
"""
import contextlib
import datetime
import json
import mimetypes
import os
import re
import shutil
import socket
import sys

# No Windows com Anaconda, o Python aberto fora do "Anaconda Prompt" pode não achar
# as DLLs do SQLite. Isto aponta para elas antes de importar o sqlite3.
if sys.platform.startswith("win"):
    for _d in (os.path.join(sys.prefix, "Library", "bin"), os.path.join(sys.prefix, "DLLs")):
        if os.path.isdir(_d):
            os.environ["PATH"] = _d + os.pathsep + os.environ.get("PATH", "")
            try:
                os.add_dll_directory(_d)
            except (AttributeError, OSError):
                pass

import sqlite3
import subprocess
import threading
import traceback
import unicodedata
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

PORTA = 8765
VERSAO = "3.38"
SERVIDOR = None  # instância em execução (para encerrar ao atualizar)

APP = os.path.dirname(os.path.abspath(__file__))
NOME_HOST = "salesops.localhost"
RAIZ = os.path.dirname(APP)
WEB = os.path.join(APP, "web")
MODELOS = os.path.join(APP, "modelos")
DADOS = os.path.join(RAIZ, "dados")
BACKUPS = os.path.join(RAIZ, "backups")
EXPORT = os.path.join(RAIZ, "exportacoes")
DOCS = os.path.join(RAIZ, "Documentação")
PASTAS_EXPORT = {"Pre-Qualificacao", "Diagnosticos", "Demonstrativos", "Suporte", "Empresas", "Relatorios", "Modelos", "Importacoes", "Leads"}
BANCO = os.path.join(DADOS, "salesops.db")

VALOR_MAX = 10_000_000  # R$ por mês; acima disso é quase certamente erro de digitação
ID_OK = re.compile(r"^[A-Za-z0-9_\-]{1,80}$")
trava = threading.Lock()


def agora():
    # 3.2: mesmo formato da tela (UTC com "Z"); a tela converte para o horário local ao mostrar
    """Data e hora atuais em UTC, no formato da interface (AAAA-MM-DDTHH:MM:SSZ).

    A interface converte para o horário local ao exibir.
    """
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def agora_local():
    """Data e hora atuais no horário do computador (usado em logs e nomes de arquivo)."""
    return datetime.datetime.now().isoformat(timespec="seconds")


def preparar_pastas():
    """Cria as pastas de dados, backups e exportações, se ainda não existirem."""
    for p in [DADOS, BACKUPS, EXPORT] + [os.path.join(EXPORT, n) for n in PASTAS_EXPORT]:
        os.makedirs(p, exist_ok=True)


@contextlib.contextmanager
def conectar():
    """Abre uma conexão com o banco SQLite e cuida da transação.

    Uso: ``with conectar() as con: ...``. Se o bloco terminar sem erro, as alterações
    são confirmadas (commit); se houver erro, tudo é desfeito (rollback). A conexão
    é sempre fechada no final.
    """
    con = sqlite3.connect(BANCO, timeout=10)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def criar_banco():
    """Cria as tabelas que ainda não existem e aplica as migrações de versões antigas.

    É seguro rodar toda vez que o app abre: ``CREATE TABLE IF NOT EXISTS`` não recria
    o que já existe, e cada coluna nova só é adicionada (``ALTER TABLE ... ADD COLUMN``)
    depois de conferir com ``PRAGMA table_info`` que ela ainda não está lá.
    Os comentários com número (ex.: "3.1:") indicam a versão que trouxe cada mudança.
    """
    with conectar() as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS leads (
              id TEXT PRIMARY KEY,
              empresa TEXT NOT NULL,
              contato TEXT,
              responsavel TEXT,
              funil TEXT,
              etapa TEXT,
              score INTEGER,
              classificacao TEXT,
              atualizado_em TEXT,
              dados TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS registros (
              id TEXT PRIMARY KEY,
              lead_id TEXT,
              empresa TEXT NOT NULL,
              tipo TEXT NOT NULL,
              data TEXT NOT NULL,
              funil TEXT,
              obs TEXT,
              criado_em TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_registros_data ON registros(data);
            CREATE TABLE IF NOT EXISTS lixeira (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              tabela TEXT NOT NULL,
              item_id TEXT NOT NULL,
              descricao TEXT,
              dados TEXT NOT NULL,
              excluido_em TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS info (chave TEXT PRIMARY KEY, valor TEXT);
            CREATE TABLE IF NOT EXISTS clientes (
              id TEXT PRIMARY KEY,
              empresa TEXT NOT NULL,
              contato TEXT,
              telefone TEXT,
              email TEXT,
              cnpj TEXT,
              lead_id TEXT,
              obs TEXT,
              criado_em TEXT
            );
            CREATE TABLE IF NOT EXISTS chamados (
              id TEXT PRIMARY KEY,
              cliente_id TEXT,
              empresa TEXT NOT NULL,
              solicitante TEXT,
              origem TEXT NOT NULL,
              prioridade TEXT NOT NULL,
              canal TEXT,
              aberto_em TEXT NOT NULL,
              resolvido_em TEXT,
              descricao TEXT,
              solucao TEXT,
              criado_em TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_chamados_aberto ON chamados(aberto_em);
            CREATE TABLE IF NOT EXISTS empresas (
              id TEXT PRIMARY KEY,
              nome TEXT NOT NULL,
              razao_social TEXT,
              cnpj TEXT,
              telefone TEXT,
              email TEXT,
              site TEXT,
              cidade TEXT,
              origem TEXT,
              segmento TEXT,
              responsavel TEXT,
              frota INTEGER,
              obs TEXT,
              criado_em TEXT,
              atualizado_em TEXT
            );
            CREATE TABLE IF NOT EXISTS anexos (
              id TEXT PRIMARY KEY,
              chamado_id TEXT NOT NULL,
              nome TEXT,
              tipo TEXT NOT NULL,
              tamanho INTEGER,
              dados BLOB NOT NULL,
              criado_em TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_anexos_chamado ON anexos(chamado_id);
            CREATE TABLE IF NOT EXISTS importacoes (
              id TEXT PRIMARY KEY,
              criado_em TEXT,
              tipo TEXT,
              arquivo TEXT,
              novos INTEGER,
              atualizados INTEGER,
              sem_mudanca INTEGER,
              ignorados INTEGER,
              erros INTEGER,
              detalhe TEXT
            );
            CREATE TABLE IF NOT EXISTS metas (
              mes TEXT PRIMARY KEY,
              contatos INTEGER,
              reunioes INTEGER,
              contratos INTEGER,
              valor REAL
            );
            """
        )
        con.execute("INSERT OR IGNORE INTO info VALUES ('criado_em', ?)", (agora(),))
        con.execute("INSERT OR REPLACE INTO info VALUES ('versao', ?)", (VERSAO,))
        # 2.5: chamado ligado direto à empresa (a empresa não precisa ser cliente)
        if "empresa_id" not in {r["name"] for r in con.execute("PRAGMA table_info(chamados)")}:
            con.execute("ALTER TABLE chamados ADD COLUMN empresa_id TEXT")
            con.execute("""UPDATE chamados SET empresa_id = (SELECT empresa_id FROM clientes WHERE clientes.id = chamados.cliente_id)
                           WHERE empresa_id IS NULL AND cliente_id IS NOT NULL""")
        # 3.0: controle de versão por linha (evita que uma janela desatualizada apague o que outra salvou)
        for t in ("leads", "empresas"):
            if "rev" not in {r["name"] for r in con.execute(f"PRAGMA table_info({t})")}:
                con.execute(f"ALTER TABLE {t} ADD COLUMN rev INTEGER NOT NULL DEFAULT 1")
        # 3.4: situação das sugestões de melhoria (Nova, Em análise, Aprovada, Implementada, Descartada)
        if "situacao" not in {r["name"] for r in con.execute("PRAGMA table_info(chamados)")}:
            con.execute("ALTER TABLE chamados ADD COLUMN situacao TEXT")
        # 3.1: registro aponta para a empresa pelo id (antes só pelo nome)
        if "empresa_id" not in {r["name"] for r in con.execute("PRAGMA table_info(registros)")}:
            con.execute("ALTER TABLE registros ADD COLUMN empresa_id TEXT")
        emp_por_nome = {}
        for r in con.execute("SELECT id, nome FROM empresas"):
            emp_por_nome.setdefault(_norm(r["nome"]), []).append(r["id"])
        unica = lambda nome: (emp_por_nome.get(_norm(nome)) or [None, None])[0] if len(emp_por_nome.get(_norm(nome)) or []) == 1 else None
        emp_do_lead = {}
        for r in con.execute("SELECT id, dados FROM leads"):
            try:
                emp_do_lead[r["id"]] = json.loads(r["dados"]).get("empresaId")
            except ValueError:
                pass
        for r in con.execute("SELECT id, lead_id, empresa FROM registros WHERE empresa_id IS NULL").fetchall():
            eid = emp_do_lead.get(r["lead_id"]) or unica(r["empresa"])
            if eid:
                con.execute("UPDATE registros SET empresa_id = ? WHERE id = ?", (eid, r["id"]))
        for r in con.execute("SELECT id, empresa FROM chamados WHERE empresa_id IS NULL").fetchall():
            eid = unica(r["empresa"])
            if eid:
                con.execute("UPDATE chamados SET empresa_id = ? WHERE id = ?", (eid, r["id"]))
        # 3.1: observações vindas do CRM com "<br />" literal
        for r in con.execute("SELECT id, obs FROM empresas WHERE obs LIKE '%<br%'").fetchall():
            con.execute("UPDATE empresas SET obs = ? WHERE id = ?",
                        (re.sub(r"(\s*<br\s*/?\s*>?\s*)+", " / ", r["obs"], flags=re.I), r["id"]))
        # 1.6: total de implantações da empresa no mês (para a meta de participação)
        if "implantacoes_total" not in {r["name"] for r in con.execute("PRAGMA table_info(metas)")}:
            con.execute("ALTER TABLE metas ADD COLUMN implantacoes_total INTEGER")
        # 1.5: cliente aponta para a empresa do cadastro único
        if "empresa_id" not in {r["name"] for r in con.execute("PRAGMA table_info(clientes)")}:
            con.execute("ALTER TABLE clientes ADD COLUMN empresa_id TEXT")
        # 1.4: valor mensal nos registros (contratos efetivados)
        if "valor" not in {r["name"] for r in con.execute("PRAGMA table_info(registros)")}:
            con.execute("ALTER TABLE registros ADD COLUMN valor REAL")
        # 3.8: canal do contato (Ligação, WhatsApp, E-mail, LinkedIn) e tentativas sem resposta
        if "canal" not in {r["name"] for r in con.execute("PRAGMA table_info(registros)")}:
            con.execute("ALTER TABLE registros ADD COLUMN canal TEXT")
        # 3.25: pessoa (do lead) com quem foi o contato, a tentativa ou a reunião
        if "pessoa" not in {r["name"] for r in con.execute("PRAGMA table_info(registros)")}:
            con.execute("ALTER TABLE registros ADD COLUMN pessoa TEXT")
        # 3.33: data de início da implantação (a data do registro é a finalização)
        if "inicio" not in {r["name"] for r in con.execute("PRAGMA table_info(registros)")}:
            con.execute("ALTER TABLE registros ADD COLUMN inicio TEXT")
        # 3.6: implantação acontece sempre no pós-venda
        con.execute("UPDATE registros SET funil = 'Pós-venda' WHERE tipo = 'implantacao' AND (funil IS NULL OR funil <> 'Pós-venda')")
        # 1.3: origem e segmento no cadastro de clientes
        cols = {r["name"] for r in con.execute("PRAGMA table_info(clientes)")}
        for c in ("origem", "segmento"):
            if c not in cols:
                con.execute(f"ALTER TABLE clientes ADD COLUMN {c} TEXT")
        # 3.20: carteira de clientes (pós-venda do CRM): mensalidade, etapa, início, responsável e situação
        for c, tipo in (("mensalidade", "REAL"), ("etapa", "TEXT"), ("inicio", "TEXT"), ("responsavel", "TEXT"),
                        ("situacao", "TEXT"), ("crm_id", "TEXT")):
            if c not in cols:
                con.execute(f"ALTER TABLE clientes ADD COLUMN {c} {tipo}")
        # Atendimentos saíram do demonstrativo comercial: viram chamados de suporte
        for r in con.execute("SELECT * FROM registros WHERE tipo = 'atendimento'").fetchall():
            cli = con.execute("SELECT id FROM clientes WHERE lower(empresa) = lower(?)", (r["empresa"],)).fetchone()
            if cli:
                cli_id = cli["id"]
            else:
                cli_id = "cl" + r["id"]
                con.execute("INSERT INTO clientes (id, empresa, lead_id, criado_em) VALUES (?,?,?,?)",
                            (cli_id, r["empresa"], r["lead_id"], agora()))
            con.execute(
                """INSERT OR IGNORE INTO chamados (id, cliente_id, empresa, origem, prioridade, aberto_em, resolvido_em, descricao, criado_em)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                ("at" + r["id"], cli_id, r["empresa"], "Outro", "Média", r["data"] + "T09:00", r["data"] + "T09:00", r["obs"], agora()))
            con.execute("DELETE FROM registros WHERE id = ?", (r["id"],))


def fazer_backup(forcar=False):
    """Copia o banco para backups/salesops_AAAA-MM-DD.db, uma vez por dia.

    Args:
        forcar: se True, faz uma cópia extra agora (backup manual), com a hora no nome.

    Guarda os 30 backups diários mais recentes e, separadamente, os 30 manuais.

    Retorna:
        O nome do arquivo criado, ou None se já havia backup do dia ou não há banco.
    """
    hoje = datetime.date.today().isoformat()
    nome = f"salesops_{hoje}.db"
    if forcar:
        nome = f"salesops_{hoje}_{datetime.datetime.now().strftime('%H%M%S')}.db"
    destino = os.path.join(BACKUPS, nome)
    if not forcar and os.path.exists(destino):
        return None
    if not os.path.exists(BANCO):
        return None
    copia = sqlite3.connect(destino)
    try:
        with conectar() as origem:
            origem.backup(copia)
    finally:
        copia.close()
    # 3.1: guarda 30 backups diários e, separadamente, 30 manuais/de atualização (um não empurra o outro para fora)
    todos = [f for f in os.listdir(BACKUPS) if f.startswith("salesops_") and f.endswith(".db")]
    diarios = sorted(f for f in todos if re.match(r"^salesops_\d{4}-\d{2}-\d{2}\.db$", f))
    outros = sorted((f for f in todos if f not in diarios), key=lambda f: os.path.getmtime(os.path.join(BACKUPS, f)))
    for velho in diarios[:-30] + outros[:-30]:
        try:
            os.remove(os.path.join(BACKUPS, velho))
        except OSError:
            pass
    return nome


def backup_antes_de_atualizar():
    """Guarda uma cópia do banco antes de migrá-lo para uma versão nova do app.

    Retorna:
        O nome do arquivo criado, ou None se o banco já está na versão atual.
    """
    if not os.path.exists(BANCO):
        return None
    try:
        con = sqlite3.connect(BANCO)
        try:
            row = con.execute("SELECT valor FROM info WHERE chave = 'versao'").fetchone()
        finally:
            con.close()
    except sqlite3.Error:
        row = None
    if row and row[0] == VERSAO:
        return None
    nome = f"salesops_antes-da-{VERSAO}_{datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S')}.db"
    os.makedirs(BACKUPS, exist_ok=True)
    copia = sqlite3.connect(os.path.join(BACKUPS, nome))
    try:
        with conectar() as origem:
            origem.backup(copia)
    finally:
        copia.close()
    return nome


class Conflito(Exception):
    """Erro de concorrência: o item foi alterado por outra janela depois que esta o carregou.

    Vira uma resposta HTTP 409 com a versão atual do item, para a interface avisar
    o usuário em vez de sobrescrever a alteração da outra janela.
    """

    def __init__(self, tabela, item_id, atual):
        super().__init__("conflito")
        self.tabela, self.item_id, self.atual = tabela, item_id, atual


def lead_de_linha(r):
    """Converte uma linha da tabela leads no objeto completo do lead.

    Os campos ficam na coluna ``dados`` (JSON); o id e a versão (rev) vêm das colunas.
    """
    return {**json.loads(r["dados"]), "id": r["id"], "rev": r["rev"]}


EMPRESA_SQL = """SELECT id, nome, razao_social AS razaoSocial, cnpj, telefone, email, site, cidade, origem, segmento,
                        responsavel, frota, obs, criado_em AS criadoEm, atualizado_em AS atualizadoEm, rev FROM empresas"""


def _proxima_rev(con, tabela, item_id, enviada, atual_fn):
    """Controle de versão por linha (concorrência otimista).

    Args:
        con: conexão aberta.
        tabela: "leads" ou "empresas".
        item_id: id do item que está sendo gravado.
        enviada: versão (rev) que a interface tinha quando carregou o item.
        atual_fn: função que devolve o item atual, usada na mensagem de conflito.

    Retorna:
        A próxima versão: 1 para item novo, rev atual + 1 para item existente.

    Erros:
        Conflito: se a versão enviada não é a atual (outra janela gravou antes).
    """
    row = con.execute(f"SELECT rev FROM {tabela} WHERE id = ?", (item_id,)).fetchone()
    if not row:
        return 1
    try:
        enviada = int(enviada)
    except (TypeError, ValueError):
        enviada = None
    if enviada != row["rev"]:
        raise Conflito(tabela, item_id, atual_fn())
    return row["rev"] + 1


def data_valida(t, com_hora=False):
    """Confere se o texto é uma data válida entre 1990 e 2100.

    Args:
        t: data no formato AAAA-MM-DD (ou AAAA-MM-DDTHH:MM se com_hora=True).
        com_hora: exige também a hora (usado nos chamados de suporte).

    Retorna:
        True se a data é válida.
    """
    t = str(t or "")
    try:
        if com_hora:
            d = datetime.datetime.strptime(t, "%Y-%m-%dT%H:%M")
        else:
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", t):
                return False
            d = datetime.datetime.strptime(t, "%Y-%m-%d")
    except ValueError:
        return False
    return 1990 <= d.year <= 2100


def salvar_lead(con, lead):
    """Valida e grava (insere ou atualiza) um lead.

    As colunas fixas (empresa, funil, etapa, score...) servem para filtros; o lead
    completo fica em JSON na coluna ``dados``.

    Retorna:
        A nova versão (rev) do lead.

    Erros:
        ValueError: id inválido ou lead sem empresa.
        Conflito: o lead foi alterado por outra janela.
    """
    lid = str(lead.get("id", ""))
    if not ID_OK.match(lid):
        raise ValueError("id de lead inválido")
    empresa = str(lead.get("empresa") or "").strip()
    if not empresa:
        raise ValueError("lead sem empresa")
    score = lead.pop("_score", None)
    classificacao = lead.pop("_classificacao", None)
    rev = _proxima_rev(con, "leads", lid, lead.pop("rev", None),
                       lambda: lead_de_linha(con.execute("SELECT id, dados, rev FROM leads WHERE id = ?", (lid,)).fetchone()))
    con.execute(
        """INSERT INTO leads (id, empresa, contato, responsavel, funil, etapa, score, classificacao, atualizado_em, dados, rev)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(id) DO UPDATE SET empresa=excluded.empresa, contato=excluded.contato,
             responsavel=excluded.responsavel, funil=excluded.funil, etapa=excluded.etapa, score=excluded.score,
             classificacao=excluded.classificacao, atualizado_em=excluded.atualizado_em, dados=excluded.dados, rev=excluded.rev""",
        (lid, empresa, lead.get("contato"), lead.get("responsavel"), lead.get("funil"), lead.get("etapa"),
         score, classificacao, lead.get("atualizadoEm") or agora(), json.dumps(lead, ensure_ascii=False), rev),
    )
    return rev


def salvar_empresa(con, e):
    """Valida e grava (insere ou atualiza) uma empresa do cadastro único.

    Retorna:
        A nova versão (rev) da empresa.

    Erros:
        ValueError: id inválido ou empresa sem nome.
        Conflito: a empresa foi alterada por outra janela.
    """
    eid = str(e.get("id", ""))
    if not ID_OK.match(eid):
        raise ValueError("id de empresa inválido")
    nome = str(e.get("nome") or "").strip()
    if not nome:
        raise ValueError("empresa sem nome")
    frota = e.get("frota")
    frota = int(float(frota)) if frota not in (None, "") else None
    rev = _proxima_rev(con, "empresas", eid, e.get("rev"),
                       lambda: dict(con.execute(EMPRESA_SQL + " WHERE id = ?", (eid,)).fetchone()))
    con.execute(
        """INSERT OR REPLACE INTO empresas (id, nome, razao_social, cnpj, telefone, email, site, cidade, origem, segmento,
             responsavel, frota, obs, criado_em, atualizado_em, rev) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (eid, nome, e.get("razaoSocial"), e.get("cnpj"), e.get("telefone"), e.get("email"), e.get("site"), e.get("cidade"),
         e.get("origem"), e.get("segmento"), e.get("responsavel"), frota, e.get("obs"), e.get("criadoEm") or agora(),
         e.get("atualizadoEm") or agora(), rev))
    return rev


CANAIS = ("Ligação", "WhatsApp", "E-mail", "LinkedIn")


def salvar_registro(con, rid, dados):
    """Valida e grava um registro da rotina comercial (a tabela fato do app).

    Regras conferidas antes de gravar:
      - tipo: contato, tentativa, reuniao, proposta, implantacao, impl_andamento ou contrato;
      - canal: Ligação, WhatsApp, E-mail ou LinkedIn (ou vazio);
      - data válida e não futura (tolerância de 1 dia por causa do fuso);
      - na implantação, o início não pode ser depois da finalização;
      - valor entre 0 e VALOR_MAX, arredondado para centavos.

    Args:
        con: conexão aberta.
        rid: id do registro (vindo do CRM é determinístico, o que torna a importação idempotente).
        dados: campos do registro enviados pela interface.

    Erros:
        ValueError: se alguma regra acima não é atendida.
    """
    if not ID_OK.match(rid):
        raise ValueError("id inválido")
    if dados.get("tipo") not in ("contato", "tentativa", "reuniao", "proposta", "implantacao", "impl_andamento", "contrato"):
        raise ValueError("tipo inválido")
    canal = dados.get("canal") or None
    if canal is not None and canal not in CANAIS:
        raise ValueError("canal inválido")
    if not data_valida(dados.get("data")):
        raise ValueError(f"data inválida: {dados.get('data')}")
    if dados["data"] > (datetime.date.today() + datetime.timedelta(days=1)).isoformat():
        raise ValueError("a data do registro está no futuro")
    inicio = dados.get("inicio") or None
    if inicio is not None and (not data_valida(inicio) or inicio > dados["data"] and dados.get("tipo") == "implantacao"):
        raise ValueError(f"data de início inválida: {inicio}")
    valor = dados.get("valor")
    if valor in ("", None):
        valor = None
    else:
        valor = float(valor)
        if not (0 <= valor <= VALOR_MAX):
            raise ValueError("valor inválido")
        valor = round(valor, 2)
    con.execute(
        """INSERT OR REPLACE INTO registros (id, lead_id, empresa_id, empresa, tipo, data, funil, obs, valor, criado_em, canal, pessoa, inicio)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (rid, dados.get("leadId") or None, dados.get("empresaId") or None, str(dados.get("empresa") or "—"), dados["tipo"],
         dados["data"], "Pós-venda" if dados["tipo"] in ("implantacao", "impl_andamento") else dados.get("funil"), dados.get("obs"), valor, dados.get("criadoEm") or agora(), canal,
         (str(dados.get("pessoa") or "").strip()[:120] or None), inicio),
    )


def salvar_cliente(con, cid, dados):
    """Valida e grava um cliente da carteira (pós-venda).

    Erros:
        ValueError: id inválido, sem empresa, situação fora de Ativo/Cancelado,
        mensalidade inválida ou data de início inválida.
    """
    if not ID_OK.match(cid) or not str(dados.get("empresa") or "").strip():
        raise ValueError("cliente inválido")
    situacao = dados.get("situacao") or "Ativo"
    if situacao not in ("Ativo", "Cancelado"):
        raise ValueError("situação do cliente inválida")
    mens = dados.get("mensalidade")
    if mens in ("", None):
        mens = None
    else:
        try:
            mens = float(mens)
        except (TypeError, ValueError):
            raise ValueError("mensalidade inválida")
        if mens < 0 or mens > 10_000_000:
            raise ValueError("mensalidade fora do limite")
    if dados.get("inicio") and not data_valida(dados["inicio"]):
        raise ValueError("data de início inválida")
    con.execute(
        """INSERT OR REPLACE INTO clientes (id, empresa, contato, telefone, email, cnpj, origem, segmento, lead_id, empresa_id, obs, criado_em,
             mensalidade, etapa, inicio, responsavel, situacao, crm_id)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (cid, dados["empresa"].strip(), dados.get("contato"), dados.get("telefone"), dados.get("email"),
         dados.get("cnpj"), dados.get("origem"), dados.get("segmento"), dados.get("leadId"), dados.get("empresaId"),
         dados.get("obs"), dados.get("criadoEm") or agora(),
         mens, dados.get("etapa") or None, dados.get("inicio") or None, dados.get("responsavel") or None, situacao,
         dados.get("crmId") or None))


def salvar_chamado(con, cid, dados):
    """Valida e grava um chamado de suporte.

    Confere datas de abertura e resolução (com hora), exige origem e prioridade e
    impede que a resolução seja anterior à abertura.

    Erros:
        ValueError: se alguma regra não é atendida.
    """
    if not ID_OK.match(cid) or not str(dados.get("empresa") or "").strip():
        raise ValueError("chamado sem cliente")
    if not data_valida(dados.get("abertoEm"), True):
        raise ValueError("data de abertura inválida")
    if dados.get("resolvidoEm") and not data_valida(dados["resolvidoEm"], True):
        raise ValueError("data de resolução inválida")
    if not dados.get("origem") or not dados.get("prioridade"):
        raise ValueError("informe origem e prioridade")
    if dados.get("situacao") and dados["situacao"] not in ("Nova", "Em análise", "Aprovada", "Implementada", "Descartada"):
        raise ValueError("situação inválida")
    if dados.get("resolvidoEm") and dados["resolvidoEm"] < dados["abertoEm"]:
        raise ValueError("a resolução não pode ser antes da abertura")
    ant = con.execute("SELECT criado_em FROM chamados WHERE id = ?", (cid,)).fetchone()
    con.execute(
        """INSERT OR REPLACE INTO chamados (id, cliente_id, empresa_id, empresa, solicitante, origem, prioridade, canal,
             aberto_em, resolvido_em, descricao, solucao, criado_em, situacao) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (cid, dados.get("clienteId") or None, dados.get("empresaId") or None, dados["empresa"].strip(), dados.get("solicitante"), dados["origem"],
         dados["prioridade"], dados.get("canal"), dados["abertoEm"], dados.get("resolvidoEm") or None,
         dados.get("descricao"), dados.get("solucao"), (ant["criado_em"] if ant and ant["criado_em"] else agora()),
         (dados.get("situacao") or "Nova") if dados["origem"] == "Sugestão de melhoria" else None))


def gravar_lote(con, lote):
    """Grava uma importação inteira de uma vez (o "Load" do ETL).

    Roda dentro de uma única transação aberta por quem chama (``with conectar()``):
    se qualquer item falhar na validação, nada é gravado. A ordem respeita as
    dependências: empresas, leads, clientes, registros, chamados e, por fim, o resumo
    da importação para auditoria.

    Args:
        con: conexão aberta.
        lote: dicionário com listas por tabela ({"leads": [...], "registros": [...], ...}).

    Retorna:
        As novas versões (rev) dos leads e empresas gravados.
    """
    revs = {"leads": {}, "empresas": {}}
    for e in lote.get("empresas") or []:
        revs["empresas"][str(e.get("id"))] = salvar_empresa(con, e)
    for lead in lote.get("leads") or []:
        revs["leads"][str(lead.get("id"))] = salvar_lead(con, lead)
    for c in lote.get("clientes") or []:
        salvar_cliente(con, str(c.get("id", "")), c)
    for r in lote.get("registros") or []:
        salvar_registro(con, str(r.get("id", "")), r)
    for c in lote.get("chamados") or []:
        salvar_chamado(con, str(c.get("id", "")), c)
    if lote.get("importacao"):
        salvar_importacao(con, lote["importacao"])
    return revs


IMPORT_TIPOS = {"leads", "empresas", "registros", "clientes", "chamados", "crm-empresas", "crm-negocios", "crm-atividades"}


def salvar_importacao(con, imp):
    """Guarda o resumo de uma importação na tabela importacoes (auditoria).

    Registra contagens (novos, atualizados, sem mudança, ignorados, erros) e o detalhe
    de cada linha com o antes e o depois. Mantém as 300 importações mais recentes.

    Erros:
        ValueError: id ou tipo de importação inválido, ou resumo grande demais.
    """
    iid = str(imp.get("id", ""))
    if not ID_OK.match(iid):
        raise ValueError("id da importação inválido")
    if imp.get("tipo") not in IMPORT_TIPOS:
        raise ValueError("tipo de importação inválido")
    detalhe = json.dumps(imp.get("detalhe") or {}, ensure_ascii=False)
    if len(detalhe) > 20 * 1024 * 1024:
        raise ValueError("resumo da importação grande demais")
    n = lambda k: int(imp.get(k) or 0)
    con.execute("""INSERT OR REPLACE INTO importacoes (id, criado_em, tipo, arquivo, novos, atualizados, sem_mudanca, ignorados, erros, detalhe)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (iid, agora(), imp["tipo"], str(imp.get("arquivo") or "")[:200], n("novos"), n("atualizados"), n("semMudanca"),
                 n("ignorados"), n("erros"), detalhe))
    # guarda as 300 mais recentes
    con.execute("DELETE FROM importacoes WHERE id NOT IN (SELECT id FROM importacoes ORDER BY criado_em DESC LIMIT 300)")


class Bloqueado(Exception):
    """Erro para operações que não podem ser feitas (ex.: excluir um lead que ainda tem registros).

    Vira uma resposta HTTP 409 com a explicação para o usuário.
    """
    pass


def _plural(n, um, varios):
    """Escreve "1 lead" ou "3 leads", conforme a quantidade."""
    return f"{n} {um if n == 1 else varios}"


def _norm(t):
    # mesmo critério da tela: minúsculas, sem acentos, espaços simples
    """Normaliza um texto para comparação: minúsculas, sem acentos e com espaços simples.

    É o mesmo critério da interface, usado para achar empresas pelo nome.
    """
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).split())


def registrar_erro(texto):
    """Anota um erro em dados/erros.log (o arquivo recomeça quando passa de 1 MB).

    Nunca levanta exceção: falhar ao registrar um erro não pode derrubar o app.
    """
    try:
        os.makedirs(DADOS, exist_ok=True)
        arq = os.path.join(DADOS, "erros.log")
        if os.path.exists(arq) and os.path.getsize(arq) > 1024 * 1024:
            os.replace(arq, arq + ".1")
        with open(arq, "a", encoding="utf-8") as f:
            f.write(f"[{agora_local()}] v{VERSAO} {texto.rstrip()}\n")
    except Exception:
        pass


def leads_da_empresa(con, empresa_id):
    """Devolve os ids dos leads ligados a uma empresa (o vínculo fica no JSON do lead)."""
    out = []
    for r in con.execute("SELECT id, dados FROM leads"):
        try:
            if json.loads(r["dados"]).get("empresaId") == empresa_id:
                out.append(r["id"])
        except ValueError:
            pass
    return out


def checar_exclusao(con, tabela, item_id, row):
    """Regras de integridade antes de excluir: lista o que ainda depende do item.

    O banco não tem chaves estrangeiras declaradas; quem garante a integridade é
    esta função. Exemplos: uma empresa com leads, um lead com registros ou um
    cliente com chamados não podem ser excluídos.

    Retorna:
        Lista de motivos (ex.: ["3 leads", "2 chamados"]); vazia se pode excluir.
    """
    motivos = []
    if tabela == "empresas":
        nome = _norm(row["nome"])
        leads = set(leads_da_empresa(con, item_id))
        n_leads = len(leads)
        # vínculo pelo id; o nome só vale para itens antigos que ainda não têm o id da empresa
        clis = [r["id"] for r in con.execute("SELECT id, empresa, empresa_id FROM clientes")
                if r["empresa_id"] == item_id or (not r["empresa_id"] and _norm(r["empresa"]) == nome)]
        n_regs = sum(1 for r in con.execute("SELECT empresa, empresa_id, lead_id FROM registros")
                     if r["empresa_id"] == item_id or r["lead_id"] in leads or (not r["empresa_id"] and _norm(r["empresa"]) == nome))
        n_chs = sum(1 for r in con.execute("SELECT empresa, cliente_id, empresa_id FROM chamados")
                    if r["empresa_id"] == item_id or r["cliente_id"] in clis or (not r["empresa_id"] and _norm(r["empresa"]) == nome))
        if n_leads:
            motivos.append(_plural(n_leads, "lead", "leads"))
        if clis:
            motivos.append("cadastro de cliente no suporte")
        if n_chs:
            motivos.append(_plural(n_chs, "chamado", "chamados"))
        if n_regs:
            motivos.append(_plural(n_regs, "registro no demonstrativo", "registros no demonstrativo"))
    elif tabela == "leads":
        n = con.execute("SELECT COUNT(*) FROM registros WHERE lead_id = ?", (item_id,)).fetchone()[0]
        if n:
            motivos.append(_plural(n, "registro no demonstrativo", "registros no demonstrativo"))
    elif tabela == "clientes":
        n = con.execute("SELECT COUNT(*) FROM chamados WHERE cliente_id = ?", (item_id,)).fetchone()[0]
        if n:
            motivos.append(_plural(n, "chamado", "chamados"))
    return motivos


def descrever(tabela, row):
    """Texto curto que identifica o item na lixeira (ex.: "Empresa X · contato · 2026-11-10")."""
    if tabela == "leads":
        d = json.loads(row["dados"] or "{}")
        return " · ".join(x for x in [row["empresa"], d.get("contato")] if x)
    if tabela == "registros":
        return f'{row["empresa"]} · {row["tipo"]} · {row["data"]}'
    if tabela == "chamados":
        return f'{row["empresa"]} · {row["origem"]} · {str(row["aberto_em"])[:10]}'
    if tabela == "empresas":
        return row["nome"]
    return row["empresa"]


def mover_para_lixeira(con, tabela, item_id):
    """Exclusão reversível: guarda o item na lixeira e depois o remove da tabela.

    Retorna:
        O id do item na lixeira.

    Erros:
        Bloqueado: item não encontrado ou com dependências (ver checar_exclusao).
    """
    row = con.execute(f"SELECT * FROM {tabela} WHERE id = ?", (item_id,)).fetchone()
    if not row:
        raise Bloqueado("item não encontrado (pode já ter sido excluído)")
    motivos = checar_exclusao(con, tabela, item_id, row)
    if motivos:
        raise Bloqueado("Não dá para excluir: ainda tem " + ", ".join(motivos) + ".")
    cur = con.execute("INSERT INTO lixeira (tabela, item_id, descricao, dados, excluido_em) VALUES (?,?,?,?,?)",
                      (tabela, item_id, descrever(tabela, row), json.dumps(dict(row), ensure_ascii=False), agora()))
    con.execute(f"DELETE FROM {tabela} WHERE id = ?", (item_id,))
    return cur.lastrowid


def restaurar_da_lixeira(con, lid):
    """Devolve um item da lixeira para a sua tabela.

    Antes confere se aquilo de que ele depende existe (ex.: para restaurar um
    registro, o lead e a empresa precisam existir).

    Retorna:
        O nome da tabela para onde o item voltou.

    Erros:
        Bloqueado: item inexistente, id já usado ou dependência ainda na lixeira.
    """
    item = con.execute("SELECT * FROM lixeira WHERE id = ?", (lid,)).fetchone()
    if not item:
        raise Bloqueado("item não está mais na lixeira")
    tabela, dados = item["tabela"], json.loads(item["dados"])
    if tabela not in ("leads", "registros", "clientes", "chamados", "empresas"):
        raise Bloqueado("tipo desconhecido")
    if con.execute(f"SELECT 1 FROM {tabela} WHERE id = ?", (dados["id"],)).fetchone():
        raise Bloqueado("já existe um item com esse identificador")

    def precisa(t, i, rotulo):
        if i and not con.execute(f"SELECT 1 FROM {t} WHERE id = ?", (i,)).fetchone():
            na = con.execute("SELECT descricao FROM lixeira WHERE tabela = ? AND item_id = ?", (t, i)).fetchone()
            raise Bloqueado(f"Restaure antes {rotulo}" + (f" “{na['descricao']}”" if na else "") + ".")
    if tabela == "leads":
        precisa("empresas", json.loads(dados.get("dados") or "{}").get("empresaId"), "a empresa")
    elif tabela == "registros":
        precisa("leads", dados.get("lead_id"), "o lead")
        precisa("empresas", dados.get("empresa_id"), "a empresa")
    elif tabela == "chamados":
        precisa("clientes", dados.get("cliente_id"), "o cliente")
        precisa("empresas", dados.get("empresa_id"), "a empresa")
    elif tabela == "clientes":
        precisa("empresas", dados.get("empresa_id"), "a empresa")
    cols = [r["name"] for r in con.execute(f"PRAGMA table_info({tabela})")]
    usar = [c for c in cols if c in dados]
    con.execute(f"INSERT INTO {tabela} ({', '.join(usar)}) VALUES ({', '.join('?' * len(usar))})", [dados[c] for c in usar])
    con.execute("DELETE FROM lixeira WHERE id = ?", (lid,))
    return tabela


def nome_seguro(nome):
    """Limpa o nome de um arquivo exportado e só aceita .xlsx ou .pdf.

    Remove caminhos e caracteres proibidos no Windows, para que ninguém consiga
    gravar fora da pasta de exportações.
    """
    nome = os.path.basename(unquote(nome or ""))
    nome = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", nome).strip(" .")
    if not re.search(r"\.(xlsx|pdf)$", nome, re.I):
        raise ValueError("tipo de arquivo não permitido")
    return nome or "arquivo.xlsx"


_RE_MES = re.compile(r"(\d{4}-\d{2})(?:-\d{2})?")
_RE_COPIA = re.compile(r" \(\d+\)$")


def mes_do_arquivo(nome, mtime=None):
    """Mês (AAAA-MM) que vai no nome do arquivo; sem data no nome, o mês do arquivo (ou o atual)."""
    m = _RE_MES.search(nome)
    if m:
        return m.group(1)
    d = datetime.datetime.fromtimestamp(mtime) if mtime else datetime.datetime.now()
    return d.strftime("%Y-%m")


def destino_exportacao(pasta, nome):
    """Caminho onde salvar um relatório: exportacoes/<tipo>/<AAAA-MM>/<nome>.

    Gerar de novo o mesmo relatório substitui o anterior; se ele estiver aberto no
    Excel, salva como "(2)". Os modelos ficam soltos na pasta Modelos.
    """
    base = os.path.join(EXPORT, pasta) if pasta == "Modelos" else os.path.join(EXPORT, pasta, mes_do_arquivo(nome))
    os.makedirs(base, exist_ok=True)
    destino = os.path.join(base, nome)
    if os.path.exists(destino):
        try:
            with open(destino, "r+b"):
                pass  # dá para escrever: substitui
        except OSError:
            destino = caminho_livre(base, nome)
    return destino


def organizar_pasta():
    """Arruma a pasta do app ao abrir (seguro rodar sempre; só mexe no que o app cria).

      - documentação e exemplos vão para "Documentação";
      - exportações soltas vão para a subpasta do mês, e cópias repetidas "(2)", "(3)"
        ficam só na mais recente;
      - remove arquivos de versões antigas que não são mais usados.

    Retorna:
        A lista do que foi feito (também anotada em dados/organizacao.log).
    """
    feito = []
    os.makedirs(DOCS, exist_ok=True)
    for nome in ("Documentacao_Tecnica_SalesOps.pdf", "Exemplos de relatórios (dados fictícios)", "HISTORICO_DE_VERSOES.txt"):
        orig, dest = os.path.join(RAIZ, nome), os.path.join(DOCS, nome)
        if not os.path.exists(orig):
            continue
        if os.path.exists(dest):
            # já existe em Documentação: fica a mais nova
            if os.path.isfile(orig) and os.path.getmtime(orig) > os.path.getmtime(dest):
                os.replace(orig, dest)
            elif os.path.isfile(orig):
                os.remove(orig)
            else:
                for f in os.listdir(orig):
                    if not os.path.exists(os.path.join(dest, f)):
                        shutil.move(os.path.join(orig, f), os.path.join(dest, f))
                shutil.rmtree(orig, ignore_errors=True)
        else:
            shutil.move(orig, dest)
        feito.append(f"{nome} -> Documentação")
    for pasta in PASTAS_EXPORT:
        raiz = os.path.join(EXPORT, pasta)
        if not os.path.isdir(raiz):
            continue
        # junta os arquivos soltos e os das subpastas para achar as cópias repetidas
        arquivos = []
        for dirpath, _, nomes in os.walk(raiz):
            for n in nomes:
                arquivos.append(os.path.join(dirpath, n))
        grupos = {}
        for f in arquivos:
            base, ext = os.path.splitext(os.path.basename(f))
            chave = (_RE_COPIA.sub("", base) + ext).lower()
            grupos.setdefault(chave, []).append(f)
        for chave, lista in grupos.items():
            lista.sort(key=os.path.getmtime, reverse=True)
            mais_novo = lista[0]
            for velho in lista[1:]:
                try:
                    os.remove(velho)
                    feito.append("apagado " + os.path.relpath(velho, RAIZ))
                except OSError:
                    pass  # aberto em outro programa: tenta de novo na próxima abertura
            base, ext = os.path.splitext(os.path.basename(mais_novo))
            nome_final = _RE_COPIA.sub("", base) + ext
            if pasta == "Modelos":
                alvo_dir = raiz
            else:
                alvo_dir = os.path.join(raiz, mes_do_arquivo(nome_final, os.path.getmtime(mais_novo)))
            alvo = os.path.join(alvo_dir, nome_final)
            if os.path.normcase(alvo) != os.path.normcase(mais_novo):
                try:
                    os.makedirs(alvo_dir, exist_ok=True)
                    os.replace(mais_novo, alvo)
                    feito.append(f"{os.path.relpath(mais_novo, RAIZ)} -> {os.path.relpath(alvo, RAIZ)}")
                except OSError:
                    pass
        # subpastas que ficaram vazias
        for dirpath, dirnames, nomes in os.walk(raiz, topdown=False):
            if dirpath != raiz and not os.listdir(dirpath):
                try:
                    os.rmdir(dirpath)
                except OSError:
                    pass
    obsoletos = [os.path.join(WEB, "salesops.svg"), os.path.join(WEB, "fonts", "PlusJakartaSans.woff2"), os.path.join(WEB, "fonts", "PlusJakartaSans-ext.woff2"),
                 os.path.join(RAIZ, "Abrir SalesOps.bat"), os.path.join(RAIZ, "Iniciar.cmd")]
    for f in obsoletos:
        if os.path.exists(f):
            try:
                os.remove(f)
                feito.append("removido " + os.path.relpath(f, RAIZ))
            except OSError:
                pass
    cache = os.path.join(RAIZ, "app", "__pycache__")
    if os.path.isdir(cache):
        shutil.rmtree(cache, ignore_errors=True)
    if feito:
        try:
            with open(os.path.join(DADOS, "organizacao.log"), "a", encoding="utf-8") as f:
                f.write(f"[{agora_local()}] v{VERSAO}\n" + "".join(f"  {x}\n" for x in feito))
        except OSError:
            pass
    return feito


TIPOS_IMAGEM = {"image/jpeg", "image/png", "image/webp", "image/gif"}
ANEXO_MAX = 8 * 1024 * 1024
ANEXOS_POR_CHAMADO = 10


def limpar_anexos_orfaos(con):
    """Apaga fotos de chamados que não existem mais (nem na lixeira)."""
    con.execute("""DELETE FROM anexos WHERE chamado_id NOT IN (SELECT id FROM chamados)
                   AND chamado_id NOT IN (SELECT item_id FROM lixeira WHERE tabela = 'chamados')""")


def caminho_livre(pasta, nome):
    """Primeiro nome livre na pasta: "arquivo.xlsx", "arquivo (2).xlsx", "arquivo (3).xlsx"..."""
    base, ext = os.path.splitext(nome)
    destino, n = os.path.join(pasta, nome), 2
    while os.path.exists(destino):
        destino = os.path.join(pasta, f"{base} ({n}){ext}")
        n += 1
    return destino


def abrir_no_explorer(caminho):
    """Abre uma pasta no gerenciador de arquivos do sistema (Explorador no Windows)."""
    if sys.platform.startswith("win"):
        os.startfile(caminho)  # noqa: abre o Explorador de Arquivos
    elif sys.platform == "darwin":
        subprocess.Popen(["open", caminho])
    else:
        subprocess.Popen(["xdg-open", caminho])


class Handler(BaseHTTPRequestHandler):
    """A API HTTP do app: recebe os pedidos da interface e responde em JSON.

    Cada método atende um tipo de pedido:
      - do_GET: leitura (ex.: /api/estado devolve todos os dados de uma vez) e arquivos da interface;
      - do_PUT: gravação de um item (lead, registro, cliente, empresa, chamado, metas, contrato);
      - do_DELETE: exclusão, que manda o item para a lixeira;
      - do_POST: ações (gravar lote, restaurar da lixeira, exportar relatório, backup, SQL Server).

    Códigos de resposta usados: 200/204 ok, 400 dado inválido, 403 origem não permitida,
    404 não encontrado, 409 conflito ou operação bloqueada, 500 erro inesperado (anotado em erros.log).
    """
    server_version = "SalesOps/" + VERSAO

    def log_message(self, *args):
        """Silencia o log padrão de cada pedido no console."""
        pass  # silencioso

    # ---------- respostas ----------
    def _json(self, obj, status=200):
        """Envia uma resposta em JSON com o código HTTP informado."""
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _erro(self, status, msg):
        """Envia uma resposta de erro em texto; erros 500 também vão para erros.log."""
        if status >= 500:
            registrar_erro(f"{self.command} {self.path}: {msg}\n{traceback.format_exc()}")
        corpo = msg.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _vazio(self):
        """Envia uma resposta de sucesso sem conteúdo (HTTP 204)."""
        self.send_response(204)
        self.end_headers()

    def _corpo(self):
        """Lê o corpo do pedido (limite de 60 MB)."""
        n = int(self.headers.get("Content-Length") or 0)
        if n > 60 * 1024 * 1024:
            raise ValueError("arquivo grande demais")
        return self.rfile.read(n) if n else b""

    def _arquivo(self, base, rel):
        """Serve um arquivo estático (HTML, JS, fontes, modelos) de dentro da pasta base.

        Recusa caminhos que tentam sair da pasta (ex.: "../").
        """
        base = os.path.normpath(base)
        caminho = os.path.normpath(os.path.join(base, rel))
        try:
            dentro = os.path.commonpath([base, caminho]) == base
        except ValueError:  # outro disco no Windows
            dentro = False
        if not dentro or not os.path.isfile(caminho):
            return self._erro(404, "não encontrado")
        tipo = mimetypes.guess_type(caminho)[0] or "application/octet-stream"
        if caminho.endswith(".js"):
            tipo = "text/javascript"
        elif caminho.endswith(".woff2"):
            tipo = "font/woff2"
        with open(caminho, "rb") as f:
            dados = f.read()
        self.send_response(200)
        self.send_header("Content-Type", tipo + ("; charset=utf-8" if tipo.startswith("text/") else ""))
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(dados)

    def _host_ok(self):
        # 3.0: só atende quem chama o app pelo endereço local (bloqueia "DNS rebinding" de sites maliciosos)
        """Segurança: só atende pedidos feitos pelo endereço local do app.

        Bloqueia o ataque de "DNS rebinding", em que um site malicioso tenta falar com
        servidores locais do computador.
        """
        return (self.headers.get("Host") or "").lower() in (f"127.0.0.1:{PORTA}", f"localhost:{PORTA}", f"{NOME_HOST}:{PORTA}")

    def _seguro(self):
        # aceita só pedidos vindos do próprio app
        """Segurança: além do endereço, exige que o pedido venha da própria página do app (cabeçalho Origin)."""
        origem = self.headers.get("Origin")
        return self._host_ok() and origem in (None, f"http://127.0.0.1:{PORTA}", f"http://localhost:{PORTA}", f"http://{NOME_HOST}:{PORTA}")

    def _ler_json(self, padrao=b"{}"):
        """Lê o corpo do pedido como JSON, recusando valores como NaN e Infinity."""
        def recusar(c):
            raise ValueError("número inválido: " + c)
        return json.loads(self._corpo() or padrao, parse_constant=recusar)

    def _conflito(self, c):
        """Responde HTTP 409 com a versão atual do item que teve conflito."""
        return self._json({"conflito": True, "tabela": c.tabela, "id": c.item_id, "atual": c.atual}, 409)

    # ---------- rotas ----------
    def do_GET(self):
        """Pedidos de leitura.

        Rotas principais:
          - /api/estado: todos os dados que a interface precisa (leads, registros, clientes,
            chamados, empresas, metas, contrato, lixeira). A interface carrega tudo de uma vez
            e calcula as métricas em memória;
          - /api/importacoes e /api/importacoes/<id>: histórico e detalhe das importações;
          - /api/versao: versão em execução (dispara a atualização automática);
          - /api/sqlserver: configuração da cópia no SQL Server;
          - /api/anexos/<id>: foto de um chamado;
          - demais caminhos: arquivos da interface (index.html, scripts, fontes) e modelos.
        """
        url = urlparse(self.path)
        p = url.path
        if not self._host_ok() or (p.startswith("/api/") and not self._seguro()):
            return self._erro(403, "acesso não permitido")
        try:
            if p == "/api/sqlserver":
                c = sqlserver_cfg()
                try:
                    _pyodbc()
                    tem = True
                except SemPyodbc:
                    tem = False
                return self._json({"servidor": c.get("servidor"), "banco": c.get("banco") or "SalesOps",
                                   "ultima": c.get("ultima"), "pyodbc": tem})
            if p == "/api/versao":
                vd = versao_no_disco()
                if vd != VERSAO:
                    reiniciar_com_versao_nova()
                return self._json({"versao": VERSAO, "versaoDisco": vd, "reiniciando": _reiniciando.is_set()})
            if p == "/api/estado":
                with conectar() as con:
                    leads = [lead_de_linha(r) for r in con.execute("SELECT id, dados, rev FROM leads")]
                    regs = [dict(r) for r in con.execute(
                        "SELECT id, lead_id AS leadId, empresa_id AS empresaId, empresa, tipo, data, funil, obs, valor, canal, pessoa, inicio, criado_em AS criadoEm FROM registros ORDER BY data")]
                    clientes = [dict(r) for r in con.execute(
                        "SELECT id, empresa, contato, telefone, email, cnpj, origem, segmento, lead_id AS leadId, empresa_id AS empresaId, obs, criado_em AS criadoEm, "
                        "mensalidade, etapa, inicio, responsavel, COALESCE(situacao, 'Ativo') AS situacao, crm_id AS crmId FROM clientes ORDER BY empresa")]
                    chamados = [dict(r) for r in con.execute(
                        """SELECT id, cliente_id AS clienteId, empresa_id AS empresaId, empresa, solicitante, origem, prioridade, canal, aberto_em AS abertoEm,
                                  resolvido_em AS resolvidoEm, descricao, solucao, situacao FROM chamados ORDER BY aberto_em""")]
                    empresas = [dict(r) for r in con.execute(EMPRESA_SQL + " ORDER BY nome")]
                    metas = {r["mes"]: dict(r) for r in con.execute("SELECT * FROM metas")}
                    anexos = [dict(r) for r in con.execute(
                        "SELECT id, chamado_id AS chamadoId, nome, tipo, tamanho, criado_em AS criadoEm FROM anexos ORDER BY criado_em, id")]
                    lixeira = [dict(r) for r in con.execute(
                        "SELECT id, tabela, item_id AS itemId, descricao, excluido_em AS excluidoEm FROM lixeira ORDER BY id DESC")]
                    row = con.execute("SELECT valor FROM info WHERE chave = 'contrato'").fetchone()
                    contrato = json.loads(row["valor"]) if row else None
                return self._json({"leads": leads, "registros": regs, "clientes": clientes, "chamados": chamados,
                                   "empresas": empresas, "metas": metas, "contrato": contrato, "lixeira": lixeira, "anexos": anexos,
                                   "info": {"pasta": RAIZ, "banco": BANCO, "versao": VERSAO, "versaoDisco": versao_no_disco()}})
            if p == "/api/importacoes":
                with conectar() as con:
                    lista = [dict(r) for r in con.execute(
                        """SELECT id, criado_em AS criadoEm, tipo, arquivo, novos, atualizados, sem_mudanca AS semMudanca, ignorados, erros
                           FROM importacoes ORDER BY criado_em DESC""")]
                return self._json(lista)
            m = re.match(r"^/api/importacoes/([^/]+)$", p)
            if m:
                with conectar() as con:
                    r = con.execute("SELECT * FROM importacoes WHERE id = ?", (unquote(m.group(1)),)).fetchone()
                if not r:
                    return self._erro(404, "importação não encontrada")
                d = dict(r)
                return self._json({"id": d["id"], "criadoEm": d["criado_em"], "tipo": d["tipo"], "arquivo": d["arquivo"],
                                   "novos": d["novos"], "atualizados": d["atualizados"], "semMudanca": d["sem_mudanca"],
                                   "ignorados": d["ignorados"], "erros": d["erros"], "detalhe": json.loads(d["detalhe"] or "{}")})
            m = re.match(r"^/api/anexos/([^/]+)$", p)
            if m:
                with conectar() as con:
                    r = con.execute("SELECT tipo, dados FROM anexos WHERE id = ?", (unquote(m.group(1)),)).fetchone()
                if not r:
                    return self._erro(404, "foto não encontrada")
                dados = bytes(r["dados"])
                self.send_response(200)
                self.send_header("Content-Type", r["tipo"])
                self.send_header("Content-Length", str(len(dados)))
                self.send_header("Cache-Control", "private, max-age=86400")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(dados)
                return
            if p.startswith("/modelos/"):
                return self._arquivo(MODELOS, unquote(p[len("/modelos/"):]))
            if p in ("/", ""):
                return self._arquivo(WEB, "index.html")
            return self._arquivo(WEB, unquote(p.lstrip("/")))
        except Exception as e:  # noqa
            return self._erro(500, str(e))

    def do_PUT(self):
        """Pedidos de gravação de um item.

        Rotas: /api/leads/<id>, /api/registros/<id>, /api/clientes/<id>, /api/empresas/<id>,
        /api/chamados/<id>, /api/metas/<AAAA-MM> e /api/contrato. Cada gravação passa pela
        função salvar_* correspondente, que valida antes de gravar.
        """
        if not self._seguro():
            return self._erro(403, "origem não permitida")
        p = urlparse(self.path).path
        try:
            dados = self._ler_json()
            m = re.match(r"^/api/leads/([^/]+)$", p)
            if m:
                dados["id"] = unquote(m.group(1))
                with trava, conectar() as con:
                    rev = salvar_lead(con, dados)
                return self._json({"revs": {"leads": {dados["id"]: rev}}})
            m = re.match(r"^/api/registros/([^/]+)$", p)
            if m:
                with trava, conectar() as con:
                    salvar_registro(con, unquote(m.group(1)), dados)
                return self._vazio()
            m = re.match(r"^/api/clientes/([^/]+)$", p)
            if m:
                with trava, conectar() as con:
                    salvar_cliente(con, unquote(m.group(1)), dados)
                return self._vazio()
            m = re.match(r"^/api/empresas/([^/]+)$", p)
            if m:
                eid = unquote(m.group(1))
                with trava, conectar() as con:
                    rev = salvar_empresa(con, {**dados, "id": eid})
                return self._json({"revs": {"empresas": {eid: rev}}})
            m = re.match(r"^/api/metas/(\d{4}-\d{2})$", p)
            if m:
                def num(k, f=int):
                    if dados.get(k) in (None, ""):
                        return None
                    v = f(dados[k])
                    if v < 0 or (f is float and v > VALOR_MAX):
                        raise ValueError(f"meta inválida: {k}")
                    return round(v, 2) if f is float else v
                with trava, conectar() as con:
                    con.execute("INSERT OR REPLACE INTO metas (mes, contatos, reunioes, contratos, valor, implantacoes_total) VALUES (?,?,?,?,?,?)",
                                (m.group(1), num("contatos"), num("reunioes"), num("contratos"), num("valor", float),
                                 num("implantacoes_total")))
                return self._vazio()
            if p == "/api/contrato":
                if not isinstance(dados, dict) or not isinstance(dados.get("indicadores"), list):
                    raise ValueError("configuração de contrato inválida")
                with trava, conectar() as con:
                    con.execute("INSERT OR REPLACE INTO info VALUES ('contrato', ?)", (json.dumps(dados, ensure_ascii=False),))
                return self._vazio()
            m = re.match(r"^/api/chamados/([^/]+)$", p)
            if m:
                with trava, conectar() as con:
                    salvar_chamado(con, unquote(m.group(1)), dados)
                return self._vazio()
            return self._erro(404, "rota não encontrada")
        except Conflito as c:
            return self._conflito(c)
        except ValueError as e:
            return self._erro(400, str(e))
        except Exception as e:  # noqa
            return self._erro(500, str(e))

    def do_DELETE(self):
        """Pedidos de exclusão.

          - /api/<tabela>/<id>: move o item para a lixeira (se não tiver dependências);
          - /api/lixeira/<n> e /api/lixeira: apagam de vez da lixeira;
          - /api/anexos/<id>: apaga uma foto.
        """
        if not self._seguro():
            return self._erro(403, "origem não permitida")
        p = urlparse(self.path).path
        m = re.match(r"^/api/lixeira/(\d+)$", p)
        if m:
            with trava, conectar() as con:
                con.execute("DELETE FROM lixeira WHERE id = ?", (int(m.group(1)),))
                limpar_anexos_orfaos(con)
            return self._vazio()
        if p == "/api/lixeira":
            with trava, conectar() as con:
                con.execute("DELETE FROM lixeira")
                limpar_anexos_orfaos(con)
            return self._vazio()
        m = re.match(r"^/api/anexos/([^/]+)$", p)
        if m:
            with trava, conectar() as con:
                con.execute("DELETE FROM anexos WHERE id = ?", (unquote(m.group(1)),))
            return self._vazio()
        m = re.match(r"^/api/(leads|registros|clientes|chamados|empresas)/([^/]+)$", p)
        if not m:
            return self._erro(404, "rota não encontrada")
        tabela, item_id = m.group(1), unquote(m.group(2))
        try:
            with trava, conectar() as con:
                lid = mover_para_lixeira(con, tabela, item_id)
            return self._json({"lixeira": lid})
        except Bloqueado as e:
            return self._erro(409, str(e))
        except Exception as e:  # noqa
            return self._erro(500, str(e))

    def do_POST(self):
        """Pedidos de ação.

        Rotas principais:
          - /api/lote: grava uma importação inteira numa transação (ver gravar_lote);
          - /api/lixeira/<n>/restaurar: restaura um item da lixeira;
          - /api/exportar?pasta=&nome=: salva um relatório gerado no navegador;
          - /api/abrir: abre uma pasta no Explorador;
          - /api/anexos: anexa uma foto a um chamado (confere tipo e assinatura do arquivo);
          - /api/backup: backup manual;
          - /api/sqlserver/sincronizar e /api/sqlserver/instalar: cópia no SQL Server;
          - /api/encerrar: usado por uma versão nova para fechar a antiga.
        """
        if not self._seguro():
            return self._erro(403, "origem não permitida")
        url = urlparse(self.path)
        p, q = url.path, parse_qs(url.query)
        try:
            m = re.match(r"^/api/lixeira/(\d+)/restaurar$", p)
            if m:
                try:
                    with trava, conectar() as con:
                        tabela = restaurar_da_lixeira(con, int(m.group(1)))
                except Bloqueado as e:
                    return self._erro(409, str(e))
                return self._json({"restaurado": tabela})
            if p in ("/api/empresas/lote", "/api/leads/lote", "/api/lote"):
                corpo = self._ler_json(b"[]")
                lote = corpo if p == "/api/lote" else {p.split("/")[2]: corpo}
                if not isinstance(lote, dict):
                    raise ValueError("lote inválido")
                with trava, conectar() as con:
                    revs = gravar_lote(con, lote)
                return self._json({"salvos": sum(len(v) for v in lote.values() if isinstance(v, list)), "revs": revs})
            if p == "/api/exportar":
                pasta = (q.get("pasta") or [""])[0]
                if pasta not in PASTAS_EXPORT:
                    raise ValueError("pasta inválida")
                nome = nome_seguro((q.get("nome") or [""])[0])
                destino = destino_exportacao(pasta, nome)
                with open(destino, "wb") as f:
                    f.write(self._corpo())
                return self._json({"caminho": destino, "relativo": os.path.relpath(destino, RAIZ)})
            if p == "/api/abrir":
                pasta = (q.get("pasta") or [""])[0]
                alvo = {"exportacoes": EXPORT, "backups": BACKUPS, "dados": DADOS}.get(pasta)
                if pasta in PASTAS_EXPORT:
                    alvo = os.path.join(EXPORT, pasta)
                if not alvo:
                    raise ValueError("pasta inválida")
                abrir_no_explorer(alvo)
                return self._json({"ok": True})
            if p == "/api/encerrar":
                # usado quando uma versão nova do app é aberta: a antiga sai do caminho
                self._json({"ok": True})
                threading.Thread(target=SERVIDOR.shutdown, daemon=True).start()
                return
            if p == "/api/anexos":
                chamado = (q.get("chamado") or [""])[0]
                aid = (q.get("id") or [""])[0]
                tipo = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                nome = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", os.path.basename(unquote((q.get("nome") or ["foto"])[0]))).strip(" .")[:120] or "foto"
                if not ID_OK.match(chamado) or not ID_OK.match(aid):
                    raise ValueError("identificador inválido")
                if tipo not in TIPOS_IMAGEM:
                    raise ValueError("só dá para anexar imagens (JPG, PNG, WEBP ou GIF)")
                dados = self._corpo()
                if not dados or len(dados) > ANEXO_MAX:
                    raise ValueError("foto vazia ou grande demais (máximo 8 MB)")
                assinatura = {"image/jpeg": dados[:3] == b"\xff\xd8\xff", "image/png": dados[:8] == b"\x89PNG\r\n\x1a\n",
                              "image/gif": dados[:4] == b"GIF8", "image/webp": dados[:4] == b"RIFF" and dados[8:12] == b"WEBP"}
                if not assinatura.get(tipo):
                    raise ValueError("o arquivo não é uma imagem válida")
                with trava, conectar() as con:
                    if not con.execute("SELECT 1 FROM chamados WHERE id = ?", (chamado,)).fetchone():
                        raise ValueError("salve o chamado antes de anexar fotos")
                    n = con.execute("SELECT COUNT(*) FROM anexos WHERE chamado_id = ?", (chamado,)).fetchone()[0]
                    if n >= ANEXOS_POR_CHAMADO and not con.execute("SELECT 1 FROM anexos WHERE id = ?", (aid,)).fetchone():
                        raise ValueError(f"máximo de {ANEXOS_POR_CHAMADO} fotos por chamado")
                    con.execute("INSERT OR REPLACE INTO anexos (id, chamado_id, nome, tipo, tamanho, dados, criado_em) VALUES (?,?,?,?,?,?,?)",
                                (aid, chamado, nome, tipo, len(dados), sqlite3.Binary(dados), agora()))
                return self._json({"id": aid, "chamadoId": chamado, "nome": nome, "tipo": tipo, "tamanho": len(dados), "criadoEm": agora()})
            if p == "/api/sqlserver/sincronizar":
                corpo = self._ler_json(b"{}")
                try:
                    res = sqlserver_sincronizar(corpo.get("servidor"), corpo.get("banco"))
                except SemPyodbc:
                    return self._erro(409, "COMPONENTE_PYODBC: falta instalar o componente pyodbc")
                except RuntimeError as e:
                    registrar_erro(f"SQL Server: {e}")
                    return self._erro(409, str(e))
                return self._json(res)
            if p == "/api/sqlserver/instalar":
                try:
                    sqlserver_instalar_pyodbc()
                except (RuntimeError, SemPyodbc, subprocess.TimeoutExpired) as e:
                    registrar_erro(f"SQL Server (instalar pyodbc): {e}")
                    return self._erro(409, str(e))
                return self._json({"ok": True})
            if p == "/api/backup":
                with trava:
                    nome = fazer_backup(forcar=True)
                return self._json({"arquivo": nome})
            return self._erro(404, "rota não encontrada")
        except Conflito as c:
            return self._conflito(c)
        except ValueError as e:
            return self._erro(400, str(e))
        except Exception as e:  # noqa
            return self._erro(500, str(e))



# ===================== 3.26: cópia do banco no SQL Server (só leitura) =====================
# O app continua gravando no SQLite. "Sincronizar com SQL Server" copia as tabelas para um banco
# no SQL Server do computador (autenticação do Windows), para consultar no SSMS ou no Power BI.
# Cada sincronização apaga e recria as tabelas numa transação só: quem consulta vê a cópia
# anterior inteira até a nova terminar.
SQLSERVER_CFG = os.path.join(DADOS, "sqlserver.json")
SQLSERVER_TABELAS = ["empresas", "leads", "registros", "clientes", "chamados", "metas", "importacoes"]
SQLSERVER_DRIVERS = ["ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"]
SQLSERVER_SERVIDORES = [r"localhost\SQLEXPRESS", "localhost", r"(localdb)\MSSQLLocalDB"]
sqlserver_trava = threading.Lock()


class SemPyodbc(Exception):
    """Erro: o componente pyodbc (necessário só para o SQL Server) não está instalado."""
    pass


def sqlserver_cfg():
    """Lê a configuração do SQL Server salva (servidor, banco, última sincronização)."""
    try:
        with open(SQLSERVER_CFG, encoding="utf-8") as f:
            c = json.load(f)
            return c if isinstance(c, dict) else {}
    except (OSError, ValueError):
        return {}


def sqlserver_salvar_cfg(c):
    """Salva a configuração do SQL Server em dados/sqlserver.json."""
    with open(SQLSERVER_CFG, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=1)


def _pyodbc():
    """Importa o pyodbc, procurando também na pasta de pacotes do usuário.

    Erros:
        SemPyodbc: se o componente não está instalado.
    """
    try:
        import pyodbc  # noqa
        return pyodbc
    except ImportError:
        # instalado agora com --user: a pasta do usuário pode não estar no caminho ainda
        import importlib
        import site
        u = site.getusersitepackages()
        if u and u not in sys.path and os.path.isdir(u):
            sys.path.append(u)
        importlib.invalidate_caches()
        try:
            import pyodbc  # noqa
            return pyodbc
        except ImportError:
            raise SemPyodbc("componente pyodbc não instalado")


def sqlserver_instalar_pyodbc():
    """Instala o pyodbc com pip (--user, sem precisar de administrador)."""
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "pyodbc"],
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise RuntimeError("não foi possível instalar o pyodbc: " + (r.stderr or r.stdout)[-600:])
    _pyodbc()
    return True


def _sqlserver_conectar(pyodbc, servidor, banco, autocommit):
    """Conecta no SQL Server com autenticação do Windows, tentando os drivers ODBC disponíveis.

    Retorna:
        (conexão, nome do driver usado).

    Erros:
        RuntimeError: se nenhum driver conseguiu conectar.
    """
    erros = []
    instalados = set(pyodbc.drivers())
    drivers = [d for d in SQLSERVER_DRIVERS if d in instalados] or SQLSERVER_DRIVERS
    for d in drivers:
        extra = ";Encrypt=yes;TrustServerCertificate=yes" if d.startswith("ODBC Driver") else ""
        cs = f"DRIVER={{{d}}};SERVER={servidor};DATABASE={banco};Trusted_Connection=yes{extra}"
        try:
            return pyodbc.connect(cs, timeout=8, autocommit=autocommit), d
        except Exception as e:  # noqa
            erros.append(f"{d}: {e}")
    raise RuntimeError(f"não conectou em {servidor}. " + " | ".join(erros)[-900:])


def _sqlserver_achar(pyodbc, cfg):
    """Descobre o SQL Server do computador: o configurado ou, se não houver, os nomes mais comuns.

    Retorna:
        (nome do servidor, conexão no banco master, driver).
    """
    tentar = [cfg["servidor"]] if cfg.get("servidor") else SQLSERVER_SERVIDORES
    erros = []
    for s in tentar:
        try:
            con, driver = _sqlserver_conectar(pyodbc, s, "master", True)
            return s, con, driver
        except RuntimeError as e:
            erros.append(str(e))
    raise RuntimeError("SQL Server não encontrado. Confira o nome do servidor (o mesmo que você usa no SSMS). "
                       + " || ".join(erros)[-1200:])


def _tipo_sqlserver(tipo):
    """Converte um tipo do SQLite para o SQL Server: INTEGER→BIGINT, REAL→FLOAT, o resto→NVARCHAR(MAX)."""
    t = (tipo or "").upper()
    if "INT" in t:
        return "BIGINT"
    if any(x in t for x in ("REAL", "FLOA", "DOUB", "NUM", "DEC")):
        return "FLOAT"
    return "NVARCHAR(MAX)"


def _q(nome):
    """Coloca um nome de tabela ou coluna entre colchetes, como o T-SQL exige."""
    return "[" + str(nome).replace("]", "]]") + "]"


def sqlserver_dados():
    """Lê o SQLite e prepara as tabelas para copiar ao SQL Server.

    Além das tabelas do app, "abre" o JSON dos leads em três tabelas planas, mais
    fáceis de consultar em SQL ou no Power BI:
      - lead_resumo: uma linha por lead (origem, segmento, funil, score, última interação);
      - lead_pessoas: uma linha por pessoa de cada lead;
      - lead_respostas_pq: uma linha por resposta da pré-qualificação (formato longo).

    Retorna:
        {tabela: (colunas [(nome, tipo)], linhas)}.
    """
    out = {}
    with trava, conectar() as con:
        for t in SQLSERVER_TABELAS:
            cols = [(r["name"], _tipo_sqlserver(r["type"])) for r in con.execute(f"PRAGMA table_info({t})")]
            if not cols:
                continue
            out[t] = (cols, [tuple(r) for r in con.execute(f"SELECT * FROM {t}")])
        leads = [dict(r) for r in con.execute("SELECT * FROM leads")]
        ultimo = {r["lead_id"]: r["data"] for r in con.execute(
            "SELECT lead_id, MAX(data) AS data FROM registros WHERE lead_id IS NOT NULL GROUP BY lead_id")}
    T, F, B = "NVARCHAR(MAX)", "FLOAT", "BIGINT"
    resumo, pessoas, respostas = [], [], []
    for l in leads:
        try:
            d = json.loads(l.get("dados") or "{}")
        except ValueError:
            d = {}
        pq = d.get("pq") if isinstance(d.get("pq"), dict) else {}
        seg = pq.get("segmento")
        seg = seg.get("r") if isinstance(seg, dict) else None
        resumo.append((l["id"], l.get("empresa"), d.get("empresaId"), d.get("contato"), d.get("cargo"), d.get("telefone"),
                       d.get("email"), d.get("funil"), d.get("etapa"), d.get("status"), d.get("origem"), seg,
                       d.get("responsavel"), d.get("cidade"), l.get("score"), l.get("classificacao"),
                       d.get("criadoEm"), l.get("atualizado_em"), ultimo.get(l["id"]) or d.get("ultimaInteracao"),
                       1 if d.get("semEmpresa") else 0))
        principal = (d.get("contato") or "").strip()
        lista = d.get("pessoas") if isinstance(d.get("pessoas"), list) else []
        nomes = set()
        for p in lista:
            if not isinstance(p, dict) or not (p.get("nome") or "").strip():
                continue
            nomes.add(p["nome"].strip().lower())
            pessoas.append((l["id"], l.get("empresa"), p["nome"].strip(), p.get("cargo") or None, p.get("telefone") or None,
                            p.get("email") or None, 1 if p["nome"].strip().lower() == principal.lower() else 0))
        if principal and principal.lower() not in nomes:
            pessoas.append((l["id"], l.get("empresa"), principal, d.get("cargo") or None, d.get("telefone") or None,
                            d.get("email") or None, 1))
        for k, v in pq.items():
            if isinstance(v, dict):
                r = v.get("r")
                if isinstance(r, list):
                    r = ", ".join(str(x) for x in r)
                if r in (None, "") and not v.get("nota"):
                    continue
                respostas.append((l["id"], l.get("empresa"), k, None if r is None else str(r), v.get("nota") or None, v.get("em") or None))
            elif v not in (None, ""):
                respostas.append((l["id"], l.get("empresa"), k, str(v), None, None))
    out["lead_resumo"] = ([("lead_id", T), ("empresa", T), ("empresa_id", T), ("contato", T), ("cargo", T), ("telefone", T),
                           ("email", T), ("funil", T), ("etapa", T), ("status", T), ("origem", T), ("segmento", T),
                           ("responsavel", T), ("cidade", T), ("score", F), ("classificacao", T), ("criado_em", T),
                           ("atualizado_em", T), ("ultima_interacao", T), ("sem_empresa", B)], resumo)
    out["lead_pessoas"] = ([("lead_id", T), ("empresa", T), ("nome", T), ("cargo", T), ("telefone", T), ("email", T),
                            ("principal", B)], pessoas)
    out["lead_respostas_pq"] = ([("lead_id", T), ("empresa", T), ("pergunta", T), ("resposta", T), ("nota", T),
                                 ("respondido_em", T)], respostas)
    return out


def sqlserver_sql(dados, banco):
    """Monta os comandos T-SQL da cópia: DROP, CREATE e INSERT de cada tabela.

    Fica separada da execução para poder ser testada sem um SQL Server.

    Retorna:
        (lista de (comando, linhas), data e hora da sincronização).
    """
    cmds = []
    for t, (cols, linhas) in dados.items():
        cmds.append((f"IF OBJECT_ID(N'dbo.{_q(t)}', N'U') IS NOT NULL DROP TABLE dbo.{_q(t)}", None))
        cmds.append((f"CREATE TABLE dbo.{_q(t)} (" + ", ".join(f"{_q(c)} {tp} NULL" for c, tp in cols) + ")", None))
        if linhas:
            cmds.append((f"INSERT INTO dbo.{_q(t)} (" + ", ".join(_q(c) for c, _ in cols) + ") VALUES ("
                         + ", ".join("?" * len(cols)) + ")", linhas))
    cmds.append(("IF OBJECT_ID(N'dbo.[_sincronizacao]', N'U') IS NULL CREATE TABLE dbo.[_sincronizacao] "
                 "([sincronizado_em] NVARCHAR(40) NULL, [versao_app] NVARCHAR(20) NULL, [tabela] NVARCHAR(100) NULL, [linhas] BIGINT NULL)", None))
    cmds.append(("DELETE FROM dbo.[_sincronizacao]", None))
    quando = agora_local()
    cmds.append(("INSERT INTO dbo.[_sincronizacao] ([sincronizado_em], [versao_app], [tabela], [linhas]) VALUES (?, ?, ?, ?)",
                 [(quando, VERSAO, t, len(l)) for t, (_, l) in dados.items()]))
    return cmds, quando


def sqlserver_sincronizar(servidor=None, banco=None):
    """Copia o banco inteiro para o SQL Server, numa transação só.

    Quem está consultando continua vendo a cópia anterior completa até a nova terminar.
    Só uma sincronização roda por vez.

    Args:
        servidor: nome do servidor (o mesmo do SSMS); None usa o salvo ou procura.
        banco: nome do banco de destino (padrão "SalesOps"), criado se não existir.

    Retorna:
        Resumo com servidor, banco, driver, linhas por tabela e tempo gasto.
    """
    if not sqlserver_trava.acquire(blocking=False):
        raise ValueError("já existe uma sincronização em andamento")
    try:
        inicio = datetime.datetime.now()
        pyodbc = _pyodbc()
        cfg = sqlserver_cfg()
        if servidor is not None:
            cfg["servidor"] = servidor.strip() or None
        banco = (banco or cfg.get("banco") or "SalesOps").strip()
        if not re.match(r"^[A-Za-z0-9_\- ]{1,100}$", banco):
            raise ValueError("nome do banco inválido (use letras, números, _ ou -)")
        srv, con, driver = _sqlserver_achar(pyodbc, cfg)
        try:
            con.cursor().execute(f"IF DB_ID(N'{banco}') IS NULL CREATE DATABASE {_q(banco)}")
        finally:
            con.close()
        dados = sqlserver_dados()
        cmds, quando = sqlserver_sql(dados, banco)
        alvo, driver = _sqlserver_conectar(pyodbc, srv, banco, False)
        try:
            cur = alvo.cursor()
            for sql, linhas in cmds:
                if linhas is None:
                    cur.execute(sql)
                else:
                    cur.executemany(sql, linhas)
            alvo.commit()
        except Exception:
            alvo.rollback()
            raise
        finally:
            alvo.close()
        res = {"servidor": srv, "banco": banco, "driver": driver, "sincronizadoEm": quando,
               "tabelas": {t: len(l) for t, (_, l) in dados.items()},
               "segundos": round((datetime.datetime.now() - inicio).total_seconds(), 1)}
        cfg.update({"servidor": srv, "banco": banco, "ultima": res})
        sqlserver_salvar_cfg(cfg)
        return res
    finally:
        sqlserver_trava.release()


def criar_atalho():
    """Cria no Windows o atalho "Abrir SalesOps" apontando para este Python e este servidor.

    Só recria se algo mudou (Python, script ou ícone).
    """
    if not sys.platform.startswith("win"):
        return
    atalho = os.path.join(RAIZ, "Abrir SalesOps.lnk")
    python = sys.executable
    if os.path.basename(python).lower() == "pythonw.exe":
        python = os.path.join(os.path.dirname(python), "python.exe")
    script = os.path.abspath(__file__)
    marca = os.path.join(DADOS, ".atalho")
    icone = os.path.join(WEB, "salesops.ico")
    icone_loc = (icone if os.path.exists(icone) else python) + ",0"
    # o tamanho do .ico entra na marca: trocar o ícone recria o atalho
    alvo_atual = python + "|" + script + "|" + icone_loc + "|" + (str(os.path.getsize(icone)) if os.path.exists(icone) else "")
    if os.path.exists(atalho) and os.path.exists(marca):
        with open(marca, encoding="utf-8") as f:
            if f.read() == alvo_atual:
                return
    print("Criando o atalho 'Abrir SalesOps'...")
    def q(t):
        return "'" + t.replace("'", "''") + "'"
    ps = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut(" + q(atalho) + ");"
        "$s.TargetPath=" + q(python) + ";"
        "$s.Arguments=" + q('"' + script + '"') + ";"
        "$s.WorkingDirectory=" + q(RAIZ) + ";"
        "$s.IconLocation=" + q(icone_loc) + ";"
        "$s.Description='Abrir o SalesOps';$s.Save()"
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                       check=True, capture_output=True, timeout=30)
    except Exception:
        try:
            import win32com.client  # pywin32, vem com o Anaconda
            s = win32com.client.Dispatch("WScript.Shell").CreateShortcut(atalho)
            s.TargetPath, s.Arguments, s.WorkingDirectory = python, '"' + script + '"', RAIZ
            s.IconLocation, s.Description = icone_loc, "Abrir o SalesOps"
            s.Save()
        except Exception as e:  # noqa
            print("AVISO: não consegui criar o atalho:", e)
            print("Python usado:", python)
            return
    with open(marca, "w", encoding="utf-8") as f:
        f.write(alvo_atual)
    print('Atalho criado: SalesOps\\Abrir SalesOps  (use ele das próximas vezes)')


class Servidor(ThreadingHTTPServer):
    # No Windows, SO_REUSEADDR deixa DOIS processos ouvirem a mesma porta (e o navegador cai no antigo).
    # Por isso usamos porta exclusiva lá.
    """Servidor HTTP com uma thread por pedido.

    No Windows usa porta exclusiva, para que duas versões do app não escutem a mesma
    porta ao mesmo tempo.
    """
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        """Liga o servidor à porta, com uso exclusivo no Windows."""
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


_disco = {"mtime": None, "versao": VERSAO}
_reiniciando = threading.Event()


def versao_no_disco():
    """Versão escrita no servidor.py da pasta (muda quando o app é atualizado).

    Só relê o arquivo quando a data de modificação muda.
    """
    arq = os.path.abspath(__file__)
    try:
        mt = os.path.getmtime(arq)
        if mt != _disco["mtime"]:
            with open(arq, encoding="utf-8") as f:
                m = re.search(r'^VERSAO = "([^"]+)"', f.read(), re.M)
            _disco.update(mtime=mt, versao=m.group(1) if m else VERSAO)
    except OSError:
        pass
    return _disco["versao"]


def reiniciar_com_versao_nova():
    """Abre o servidor atualizado numa janela nova; ele encerra este processo ao subir."""
    if _reiniciando.is_set():
        return
    _reiniciando.set()
    args = [sys.executable, os.path.abspath(__file__)]
    env = dict(os.environ, SALESOPS_SEM_NAVEGADOR="1")  # a aba que já está aberta recarrega sozinha
    try:
        if os.name == "nt":
            subprocess.Popen(args, cwd=RAIZ, env=env, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        else:
            subprocess.Popen(args, cwd=RAIZ, env=env)
    except Exception as e:  # noqa
        print("Não consegui reiniciar sozinho:", e)
        _reiniciando.clear()


def eh_salesops():
    """Confere se quem está usando a porta é mesmo o SalesOps (pelo cabeçalho Server)."""
    import urllib.request
    import urllib.error
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORTA}/api/versao", timeout=2) as r:
            return (r.headers.get("Server") or "").startswith("SalesOps")
    except urllib.error.HTTPError as e:
        return (e.headers.get("Server") or "").startswith("SalesOps")
    except Exception:
        return False


def matar_quem_usa_a_porta():
    """Último recurso no Windows: encerra o processo antigo do SalesOps que ainda segura a porta.

    Só age se confirmar que é o SalesOps.
    """
    if os.name != "nt" or not eh_salesops():
        return False
    try:
        saida = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return False
    pids = set()
    for linha in saida.splitlines():
        partes = linha.split()
        if len(partes) >= 5 and partes[1].endswith(f":{PORTA}") and partes[3].upper() in ("LISTENING", "ESCUTANDO"):
            if partes[4].isdigit() and int(partes[4]) != os.getpid():
                pids.add(partes[4])
    for pid in pids:
        subprocess.run(["taskkill", "/PID", pid, "/F"], capture_output=True, timeout=10)
    return bool(pids)


def ja_rodando():
    """True se já existe algo escutando na porta do app."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", PORTA)) == 0


def versao_rodando():
    """Versão do SalesOps já aberto em outra janela, ou None se for uma versão antiga sem esse dado."""
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORTA}/api/versao", timeout=2) as r:
            return json.loads(r.read().decode("utf-8")).get("versao")
    except Exception:
        return None


def encerrar_antigo():
    """Pede para a versão antiga do app se encerrar e espera até 6 segundos a porta liberar."""
    import time
    import urllib.request
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{PORTA}/api/encerrar", data=b"", method="POST")
        urllib.request.urlopen(req, timeout=3).read()
    except Exception:
        return False
    for _ in range(30):
        if not ja_rodando():
            return True
        time.sleep(0.2)
    return False


def tirar_versao_antiga():
    """Fecha a versão antiga: primeiro pedindo com educação, depois encerrando o processo."""
    if encerrar_antigo():
        return True
    import time
    if matar_quem_usa_a_porta():
        for _ in range(30):
            if not ja_rodando():
                return True
            time.sleep(0.2)
    return False


def main():
    """Ponto de entrada: prepara tudo e sobe o servidor.

    Ordem:
      1. se o app já está aberto: na mesma versão, só abre o navegador; em versão antiga, fecha a antiga;
      2. cria as pastas;
      3. faz backup ANTES de migrar o banco;
      4. cria e migra o banco (criar_banco);
      5. organiza a pasta e cria o atalho;
      6. sobe o servidor em 127.0.0.1:8765 e abre o navegador.
    """
    global SERVIDOR
    endereco = f"http://{NOME_HOST}:{PORTA}/"  # *.localhost aponta para este computador (Chrome, Edge e Firefox)
    if ja_rodando():
        v = versao_rodando()
        if v == VERSAO:
            print("O SalesOps já está aberto em outra janela. Abrindo o navegador...")
            preparar_pastas()
            criar_atalho()
            webbrowser.open(endereco)
            return
        if not eh_salesops():
            print()
            print(f"  ATENÇÃO: a porta {PORTA} está sendo usada por outro programa (não é o SalesOps).")
            print("  Feche esse programa ou reinicie o computador e abra o SalesOps de novo.")
            print()
            registrar_erro(f"porta {PORTA} ocupada por outro programa")
            input("  Aperte Enter para fechar esta janela...")
            return
        print("Há uma versão anterior do SalesOps aberta. Atualizando...")
        if not tirar_versao_antiga():
            print()
            print("  ATENÇÃO: uma versão antiga do SalesOps ainda está aberta em outra janela preta.")
            print("  Feche TODAS as janelas pretas do SalesOps e abra pelo atalho de novo.")
            print()
            input("  Aperte Enter para fechar esta janela...")
            return
    preparar_pastas()
    # 3.1: backups ANTES das migrações do banco
    try:
        b = backup_antes_de_atualizar()
        if b:
            print(f"Cópia de segurança antes da atualização: backups\\{b}")
        b = fazer_backup()
        if b:
            print(f"Backup do dia criado: backups\\{b}")
    except Exception as e:  # noqa
        print("Aviso: não foi possível criar o backup:", e)
        registrar_erro("backup: " + traceback.format_exc())
    criar_banco()
    try:
        arrumado = organizar_pasta()
        if arrumado:
            print(f"Pasta organizada ({len(arrumado)} ajuste(s)); detalhes em dados\\organizacao.log")
    except Exception:  # noqa
        registrar_erro("organizar pasta: " + traceback.format_exc())
    criar_atalho()
    servidor = SERVIDOR = Servidor(("127.0.0.1", PORTA), Handler)
    print("=" * 60)
    print("  SalesOps está rodando em", endereco)
    print("  Dados salvos em:", BANCO)
    print("  MANTENHA ESTA JANELA ABERTA enquanto usa o app.")
    print("  Para encerrar, feche esta janela.")
    print("=" * 60)
    if not os.environ.get("SALESOPS_SEM_NAVEGADOR"):
        threading.Timer(0.8, lambda: webbrowser.open(endereco)).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    servidor.server_close()
    if not ja_rodando():
        print("SalesOps encerrado.")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa
        # 3.1: erro na abertura não some mais: fica na tela e em dados\erros.log
        detalhe = traceback.format_exc()
        registrar_erro("falha ao abrir: " + detalhe)
        print()
        print("  O SalesOps não conseguiu abrir. Detalhes:")
        print(detalhe)
        print("  (salvo também em dados\\erros.log)")
        try:
            input("  Aperte Enter para fechar esta janela...")
        except Exception:
            pass
