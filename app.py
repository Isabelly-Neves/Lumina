import os
import math
import hmac
import secrets
import sqlite3
from datetime import datetime, date
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
# Chave de sessão segura (em produção vem da variável de ambiente SECRET_KEY)
app.secret_key = os.environ.get("SECRET_KEY", "dev-furo-delicado-chave-local-2026")

# Caminho do banco de demonstração (fictício, seguro para testes e prints)
# O banco real do studio nunca deve ir para o GitHub
DB_PATH = os.environ.get("DATABASE_PATH", "furo_delicado_demo.db")


# Cookies de sessão mais seguros (o JavaScript não lê o cookie; ele não vai em requisições de outros sites)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

# ---------- Listas usadas nos formulários e nas validações ----------
FORMAS_PAGAMENTO = ["Pix", "Dinheiro", "Cartão Débito", "Cartão Crédito"]
CATEGORIAS_ENTRADA = ["Perfuração", "Lobuloplastia", "Venda de Joias", "Atualização de Joias", "Evento Parceria"]
CATEGORIAS_SAIDA = ["Material Descartável", "Compra de Joias", "Funcionária", "Alimentação Recepção",
                    "Gestão de Anúncios", "Anúncios Patrocinados", "Água e Luz"]
# Locais da categoria "Perfuração".
LOCAIS_PERFURACAO = ["Orelha", "Nariz", "Sobrancelha", "Umbigo", "Outro"]
MAX_PARCELAS = 12


@app.context_processor
def injetar_listas():
    """Deixa as listas acima disponíveis em TODOS os templates."""
    return dict(FORMAS_PAGAMENTO=FORMAS_PAGAMENTO, CATEGORIAS_ENTRADA=CATEGORIAS_ENTRADA,
                CATEGORIAS_SAIDA=CATEGORIAS_SAIDA, LOCAIS_PERFURACAO=LOCAIS_PERFURACAO,
                MAX_PARCELAS=MAX_PARCELAS)


# ---------- Proteção contra pedidos forjados (CSRF) ----------
def token_csrf():
    """Cria (uma vez por sessão) um código secreto que vai escondido nos formulários."""
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


app.jinja_env.globals["csrf_token"] = token_csrf


@app.before_request
def verificar_csrf():
    """Todo POST precisa trazer o código secreto da sessão; senão é recusado."""
    if request.method == "POST":
        enviado = request.form.get("csrf", "").encode()
        esperado = session.get("csrf", "").encode()
        if not esperado or not hmac.compare_digest(enviado, esperado):
            abort(400)


@app.errorhandler(400)
def pedido_invalido(erro):
    return "Pedido inválido ou sessão expirada. Volte, recarregue a página e tente de novo.", 400


def get_db():
    """Abre conexão com o banco SQLite retornando linhas como dicionário."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Cria as tabelas caso ainda não existam e popula dados fictícios de demonstração."""
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            usuario TEXT UNIQUE NOT NULL,
            senha_hash TEXT NOT NULL,
            is_demo INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS lancamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            tipo TEXT NOT NULL CHECK(tipo IN ('entrada', 'saida')),
            categoria TEXT NOT NULL,
            descricao TEXT NOT NULL,
            valor_bruto REAL NOT NULL,
            taxa_percentual REAL DEFAULT 0,
            valor_liquido REAL NOT NULL,
            forma_pagamento TEXT NOT NULL,
            detalhe TEXT NOT NULL DEFAULT '',
            parcelas INTEGER NOT NULL DEFAULT 1
        )
    """)

    # MIGRAÇÃO: bancos criados antes desta versão ganham as colunas novas sem perder dados
    colunas = [c["name"] for c in cur.execute("PRAGMA table_info(lancamentos)").fetchall()]
    if "detalhe" not in colunas:
        cur.execute("ALTER TABLE lancamentos ADD COLUMN detalhe TEXT NOT NULL DEFAULT ''")
    if "parcelas" not in colunas:
        cur.execute("ALTER TABLE lancamentos ADD COLUMN parcelas INTEGER NOT NULL DEFAULT 1")
    # "Perfuração Auricular" vira "Perfuração" com local "Orelha"
    cur.execute("UPDATE lancamentos SET detalhe = 'Orelha' WHERE categoria = 'Perfuração Auricular'")
    cur.execute("UPDATE lancamentos SET categoria = 'Perfuração' WHERE categoria = 'Perfuração Auricular'")

    # Cria conta de demonstração padrão para o professor/avaliador testar
    cur.execute("SELECT id FROM usuarios WHERE usuario = ?", ("demo",))
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO usuarios (nome, usuario, senha_hash, is_demo) VALUES (?, ?, ?, ?)",
            ("Modo Demonstração (Fictício)", "demo", generate_password_hash("demo123"), 1),
        )

    # Popula lançamentos fictícios caso o banco esteja vazio
    cur.execute("SELECT COUNT(*) as total FROM lancamentos")
    if cur.fetchone()["total"] == 0:
        hoje = date.today().strftime("%Y-%m-%d")
        mes_atual = date.today().strftime("%Y-%m")
        dados_demo = [
            # (data, tipo, categoria, descrição, bruto, taxa %, líquido, pagamento, local, parcelas)
            (hoje, "entrada", "Perfuração", "Perfuração Hélix + Joia Titânio", 180.00, 3.5, 173.70, "Cartão Crédito", "Orelha", 2),
            (hoje, "entrada", "Venda de Joias", "Argola Ouro 18k + Labret", 240.00, 0.0, 240.00, "Pix", "", 1),
            (hoje, "saida", "Material Descartável", "Agulhas esterilizadas e luvas", 65.00, 0.0, 65.00, "Pix", "", 1),
            (f"{mes_atual}-05", "entrada", "Lobuloplastia", "Lobuloplastia não cirúrgica bilateral", 450.00, 0.0, 450.00, "Pix", "", 1),
            (f"{mes_atual}-08", "entrada", "Perfuração", "2 Furos Lóbulo + Conch", 220.00, 1.99, 215.62, "Cartão Débito", "Orelha", 1),
            (f"{mes_atual}-09", "entrada", "Perfuração", "Perfuração de nariz + joia", 150.00, 0.0, 150.00, "Pix", "Nariz", 1),
            (f"{mes_atual}-10", "entrada", "Atualização de Joias", "Troca para topo zircônia", 95.00, 0.0, 95.00, "Dinheiro", "", 1),
            (f"{mes_atual}-11", "entrada", "Evento Parceria", "Pop-up Loja de Joias (4 atendimentos)", 620.00, 3.5, 598.30, "Cartão Crédito", "", 3),
            (f"{mes_atual}-12", "saida", "Compra de Joias", "Reposição estoque titânio", 310.00, 0.0, 310.00, "Pix", "", 1),
            (f"{mes_atual}-14", "saida", "Funcionária", "Fixo semanal + comissão", 280.00, 0.0, 280.00, "Pix", "", 1),
            (f"{mes_atual}-15", "saida", "Anúncios Patrocinados", "Impulsionamento Instagram", 90.00, 0.0, 90.00, "Cartão Crédito", "", 1),
            (f"{mes_atual}-16", "saida", "Água e Luz", "Conta de energia do studio", 115.00, 0.0, 115.00, "Pix", "", 1),
        ]
        cur.executemany("""
            INSERT INTO lancamentos (data, tipo, categoria, descricao, valor_bruto, taxa_percentual, valor_liquido, forma_pagamento, detalhe, parcelas)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, dados_demo)

    conn.commit()
    conn.close()


def login_required(f):
    """Protege as rotas da área financeira contra acesso não autenticado."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("usuario_id"):
            flash("Faça login ou use o Modo Demonstração para acessar o painel.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


@app.template_filter("brl")
def formatar_brl(valor):
    """Formata números float para moeda brasileira: R$ 1.234,56"""
    if valor is None:
        valor = 0.0
    texto = f"{float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


@app.template_filter("data_br")
def formatar_data_br(data_iso):
    """Converte YYYY-MM-DD para dd/mm/aaaa"""
    try:
        return datetime.strptime(data_iso, "%Y-%m-%d").strftime("%d/%m/%Y")
    except Exception:
        return data_iso


# ================= ROTAS PÚBLICAS =================

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        senha = request.form.get("senha", "")

        conn = get_db()
        user = conn.execute("SELECT * FROM usuarios WHERE usuario = ?", (usuario,)).fetchone()
        conn.close()

        if user and check_password_hash(user["senha_hash"], senha):
            session["usuario_id"] = user["id"]
            session["usuario_nome"] = user["nome"]
            session["is_demo"] = bool(user["is_demo"])
            flash(f"Bem-vinda, {user['nome']}!", "success")
            return redirect(url_for("painel"))

        flash("Usuário ou senha inválidos. Verifique os dados e tente novamente.", "error")

    return render_template("login.html")


@app.route("/entrar-demo", methods=["POST"])
def entrar_demo():
    """Atalho seguro para o avaliador entrar diretamente com dados fictícios."""
    conn = get_db()
    user = conn.execute("SELECT * FROM usuarios WHERE usuario = 'demo'").fetchone()
    conn.close()
    if user:
        session["usuario_id"] = user["id"]
        session["usuario_nome"] = user["nome"]
        session["is_demo"] = True
        flash("Você entrou no Modo Demonstração com dados fictícios.", "success")
        return redirect(url_for("painel"))
    return redirect(url_for("login"))


@app.route("/logout")
def logout():
    session.clear()
    flash("Sessão encerrada com segurança.", "success")
    return redirect(url_for("index"))


# ================= ROTAS DA ÁREA LOGADA =================

MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
         "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]


def nome_mes(ano_mes):
    """'2026-11' vira 'Novembro de 2026'."""
    ano, mes = ano_mes.split("-")
    return f"{MESES[int(mes) - 1]} de {ano}"


def deslocar_mes(ano_mes, quantidade):
    """Anda para frente ou para trás: deslocar_mes('2026-01', -1) devolve '2025-12'."""
    ano, mes = map(int, ano_mes.split("-"))
    total = ano * 12 + (mes - 1) + quantidade
    return f"{total // 12:04d}-{total % 12 + 1:02d}"


@app.route("/painel")
@login_required
def painel():
    conn = get_db()
    hoje = date.today().strftime("%Y-%m-%d")
    mes_atual = date.today().strftime("%Y-%m")

    # Mês que está sendo exibido: vem de ?mes=AAAA-MM (se for inválido, usa o mês atual)
    mes = request.args.get("mes", "")
    try:
        datetime.strptime(mes + "-01", "%Y-%m-%d")
    except ValueError:
        mes = mes_atual
    # O primeiro mês navegável é o do lançamento mais antigo; nunca mostramos meses futuros
    primeiro = conn.execute("SELECT MIN(substr(data, 1, 7)) AS m FROM lancamentos").fetchone()["m"] or mes_atual
    mes = max(min(mes, mes_atual), min(primeiro, mes_atual))   # texto AAAA-MM compara na ordem certa
    mes_anterior = deslocar_mes(mes, -1) if mes > primeiro else None
    mes_seguinte = deslocar_mes(mes, 1) if mes < mes_atual else None

    # Totais do dia
    ent_dia = conn.execute(
        "SELECT COALESCE(SUM(valor_liquido), 0) as total FROM lancamentos WHERE tipo='entrada' AND data=?", (hoje,)
    ).fetchone()["total"]
    sai_dia = conn.execute(
        "SELECT COALESCE(SUM(valor_liquido), 0) as total FROM lancamentos WHERE tipo='saida' AND data=?", (hoje,)
    ).fetchone()["total"]

    # Totais do mês
    ent_mes = conn.execute(
        "SELECT COALESCE(SUM(valor_liquido), 0) as total FROM lancamentos WHERE tipo='entrada' AND data LIKE ?", (f"{mes}%",)
    ).fetchone()["total"]
    sai_mes = conn.execute(
        "SELECT COALESCE(SUM(valor_liquido), 0) as total FROM lancamentos WHERE tipo='saida' AND data LIKE ?", (f"{mes}%",)
    ).fetchone()["total"]

    # Ranking de serviços que dão mais retorno no mês
    ranking = conn.execute("""
        SELECT categoria, COUNT(*) as qtd, SUM(valor_liquido) as total_liquido
        FROM lancamentos
        WHERE tipo = 'entrada' AND data LIKE ?
        GROUP BY categoria
        ORDER BY total_liquido DESC
    """, (f"{mes}%",)).fetchall()

    # Perfurações do mês separadas por local (nariz, orelha, umbigo...)
    perf_locais = conn.execute("""
        SELECT COALESCE(NULLIF(detalhe, ''), 'Não informado') AS local,
               COUNT(*) AS qtd, SUM(valor_liquido) AS total_liquido
        FROM lancamentos
        WHERE tipo = 'entrada' AND categoria = 'Perfuração' AND data LIKE ?
        GROUP BY local
        ORDER BY total_liquido DESC
    """, (f"{mes}%",)).fetchall()

    conn.close()

    return render_template(
        "painel.html",
        ent_dia=ent_dia,
        sai_dia=sai_dia,
        lucro_dia=ent_dia - sai_dia,
        ent_mes=ent_mes,
        sai_mes=sai_mes,
        lucro_mes=ent_mes - sai_mes,
        ranking=ranking,
        perf_locais=perf_locais,
        mes=mes,
        nome_mes=nome_mes(mes),
        eh_mes_atual=(mes == mes_atual),
        mes_anterior=mes_anterior,
        nome_anterior=nome_mes(mes_anterior) if mes_anterior else "",
        mes_seguinte=mes_seguinte,
        nome_seguinte=nome_mes(mes_seguinte) if mes_seguinte else "",
    )


@app.route("/lancamentos")
@login_required
def lancamentos():
    busca = request.args.get("q", "").strip()
    tipo = request.args.get("tipo", "todos")
    categoria = request.args.get("categoria", "")
    pagamento = request.args.get("pagamento", "")

    query = "SELECT * FROM lancamentos WHERE 1=1"
    params = []

    if tipo in ("entrada", "saida"):
        query += " AND tipo = ?"
        params.append(tipo)
    if categoria:
        query += " AND categoria = ?"
        params.append(categoria)
    if pagamento:
        query += " AND forma_pagamento = ?"
        params.append(pagamento)
    if busca:
        query += " AND (descricao LIKE ? OR categoria LIKE ? OR detalhe LIKE ?)"
        params.extend([f"%{busca}%", f"%{busca}%", f"%{busca}%"])

    query += " ORDER BY data DESC, id DESC"

    conn = get_db()
    itens = conn.execute(query, params).fetchall()
    categorias = conn.execute("SELECT DISTINCT categoria FROM lancamentos ORDER BY categoria").fetchall()
    conn.close()

    return render_template(
        "lancamentos.html",
        itens=itens,
        categorias=[c["categoria"] for c in categorias],
        filtro_q=busca,
        filtro_tipo=tipo,
        filtro_categoria=categoria,
        filtro_pagamento=pagamento,
    )


# ---------- Leitura e validação dos formulários de lançamento ----------
def numero(texto):
    """Converte '12,5' ou '12.5' em número. Devolve None se não for um número válido."""
    try:
        valor = float(str(texto).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None
    return valor if math.isfinite(valor) else None


def ler_dados_comuns(form):
    """Lê e valida o que é comum à visita: tipo, data, forma de pagamento, parcelas e taxa."""
    erros = []

    tipo = form.get("tipo", "entrada")
    if tipo not in ("entrada", "saida"):
        erros.append("Escolha se o lançamento é uma entrada ou uma saída.")
        tipo = "entrada"

    data_txt = form.get("data", "")
    try:
        datetime.strptime(data_txt, "%Y-%m-%d")
    except ValueError:
        erros.append("Informe uma data válida.")
        data_txt = date.today().strftime("%Y-%m-%d")

    forma = form.get("forma_pagamento", "Pix")
    if forma not in FORMAS_PAGAMENTO:
        erros.append("Escolha uma forma de pagamento válida.")
        forma = "Pix"

    # Parcelas só existem no cartão de crédito; nas outras formas é sempre 1
    parcelas = 1
    if forma == "Cartão Crédito":
        try:
            parcelas = int(form.get("parcelas", "1"))
        except ValueError:
            parcelas = 0
        if not 1 <= parcelas <= MAX_PARCELAS:
            erros.append(f"Escolha de 1 a {MAX_PARCELAS} parcelas.")
            parcelas = 1

    # Taxa da maquininha: só vale para entradas
    taxa = 0.0
    if tipo == "entrada":
        taxa_lida = numero(form.get("taxa_percentual") or "0")
        if taxa_lida is None or not 0 <= taxa_lida <= 30:
            erros.append("A taxa da maquininha deve estar entre 0% e 30%.")
        else:
            taxa = taxa_lida

    comum = {"tipo": tipo, "data": data_txt, "forma_pagamento": forma, "parcelas": parcelas, "taxa": taxa}
    return comum, erros


def ler_item(comum, categoria, descricao, valor_txt, detalhe):
    """Valida um serviço/item e calcula o valor líquido (descontando a taxa nas entradas)."""
    erros = []
    permitidas = CATEGORIAS_ENTRADA if comum["tipo"] == "entrada" else CATEGORIAS_SAIDA
    if categoria not in permitidas:
        nome_tipo = "entrada" if comum["tipo"] == "entrada" else "saída"
        erros.append(f'A categoria "{categoria}" não é de {nome_tipo}. Escolha uma categoria de {nome_tipo}.')

    valor = numero(valor_txt)
    if valor is None or valor <= 0 or valor > 1_000_000:
        erros.append("Informe um valor maior que zero.")
        valor = 0.0

    # O local só faz sentido para perfurações
    if categoria != "Perfuração" or detalhe not in LOCAIS_PERFURACAO:
        detalhe = ""

    descricao = (descricao or "").strip()[:120] or categoria

    if comum["tipo"] == "entrada" and comum["taxa"] > 0:
        liquido = round(valor * (1 - comum["taxa"] / 100.0), 2)
    else:
        liquido = round(valor, 2)

    item = {"categoria": categoria, "descricao": descricao, "valor_bruto": round(valor, 2),
            "valor_liquido": liquido, "detalhe": detalhe}
    return item, erros


def primeiro(form, nome):
    """Primeiro valor de um campo que pode repetir (categoria[], descricao[]...)."""
    lista = form.getlist(nome)
    return lista[0] if lista else ""


@app.route("/novo-lancamento", methods=["GET", "POST"])
@login_required
def novo_lancamento():
    hoje = date.today().strftime("%Y-%m-%d")
    if request.method == "POST":
        comum, erros = ler_dados_comuns(request.form)

        # Vários serviços na mesma visita: cada campo chega como uma lista
        categorias = request.form.getlist("categoria[]")
        descricoes = request.form.getlist("descricao[]")
        valores = request.form.getlist("valor[]")
        detalhes = request.form.getlist("detalhe[]")
        descricoes += [""] * (len(categorias) - len(descricoes))
        detalhes += [""] * (len(categorias) - len(detalhes))

        itens_form = []
        itens_validos = []
        for cat, desc, val, det in zip(categorias, descricoes, valores, detalhes):
            itens_form.append({"categoria": cat, "descricao": desc, "valor": val, "detalhe": det})
            if not val.strip():
                continue  # item em branco é ignorado
            item, erros_item = ler_item(comum, cat, desc, val, det)
            erros += erros_item
            itens_validos.append(item)

        if not itens_validos and not erros:
            erros.append("Informe ao menos um valor válido para salvar.")

        if erros:
            for mensagem in erros:
                flash(mensagem, "error")
            return render_template("novo_lancamento.html", hoje=hoje, form=request.form,
                                   itens_form=itens_form or [{}]), 400

        conn = get_db()
        for item in itens_validos:
            conn.execute("""
                INSERT INTO lancamentos (data, tipo, categoria, descricao, valor_bruto, taxa_percentual,
                                         valor_liquido, forma_pagamento, detalhe, parcelas)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (comum["data"], comum["tipo"], item["categoria"], item["descricao"], item["valor_bruto"],
                  comum["taxa"], item["valor_liquido"], comum["forma_pagamento"], item["detalhe"], comum["parcelas"]))
        conn.commit()
        conn.close()
        flash(f"{len(itens_validos)} lançamento(s) registrado(s) com sucesso!", "success")
        return redirect(url_for("painel"))

    return render_template("novo_lancamento.html", hoje=hoje, form={}, itens_form=[{}])


def buscar_lancamento(conn, lid):
    return conn.execute("SELECT * FROM lancamentos WHERE id = ?", (lid,)).fetchone()


@app.route("/lancamento/<int:lid>/editar", methods=["GET", "POST"])
@login_required
def editar_lancamento(lid):
    conn = get_db()
    atual = buscar_lancamento(conn, lid)
    if not atual:
        conn.close()
        flash("Lançamento não encontrado.", "error")
        return redirect(url_for("lancamentos"))

    if request.method == "POST":
        comum, erros = ler_dados_comuns(request.form)
        item_form = {"categoria": primeiro(request.form, "categoria[]"),
                     "descricao": primeiro(request.form, "descricao[]"),
                     "valor": primeiro(request.form, "valor[]"),
                     "detalhe": primeiro(request.form, "detalhe[]")}
        item, erros_item = ler_item(comum, item_form["categoria"], item_form["descricao"],
                                    item_form["valor"], item_form["detalhe"])
        erros += erros_item

        if erros:
            conn.close()
            for mensagem in erros:
                flash(mensagem, "error")
            return render_template("editar_lancamento.html", lid=lid, form=request.form, item=item_form), 400

        conn.execute("""
            UPDATE lancamentos
            SET data = ?, tipo = ?, categoria = ?, descricao = ?, valor_bruto = ?, taxa_percentual = ?,
                valor_liquido = ?, forma_pagamento = ?, detalhe = ?, parcelas = ?
            WHERE id = ?
        """, (comum["data"], comum["tipo"], item["categoria"], item["descricao"], item["valor_bruto"],
              comum["taxa"], item["valor_liquido"], comum["forma_pagamento"], item["detalhe"],
              comum["parcelas"], lid))
        conn.commit()
        conn.close()
        flash("Lançamento atualizado com sucesso!", "success")
        return redirect(url_for("lancamentos"))

    conn.close()
    form = {"tipo": atual["tipo"], "data": atual["data"], "forma_pagamento": atual["forma_pagamento"],
            "parcelas": atual["parcelas"], "taxa_percentual": atual["taxa_percentual"]}
    item = {"categoria": atual["categoria"], "descricao": atual["descricao"],
            "valor": f"{atual['valor_bruto']:.2f}", "detalhe": atual["detalhe"]}
    return render_template("editar_lancamento.html", lid=lid, form=form, item=item)


@app.route("/lancamento/<int:lid>/excluir", methods=["GET", "POST"])
@login_required
def excluir_lancamento(lid):
    """GET mostra a tela de confirmação; só o POST (botão "Sim, apagar") apaga de verdade."""
    conn = get_db()
    atual = buscar_lancamento(conn, lid)
    if not atual:
        conn.close()
        flash("Lançamento não encontrado.", "error")
        return redirect(url_for("lancamentos"))

    if request.method == "POST":
        conn.execute("DELETE FROM lancamentos WHERE id = ?", (lid,))
        conn.commit()
        conn.close()
        flash("Lançamento apagado.", "success")
        return redirect(url_for("lancamentos"))

    conn.close()
    return render_template("excluir_lancamento.html", item=atual)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
