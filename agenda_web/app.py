import os
from datetime import datetime, timedelta
from functools import wraps
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify

load_dotenv()

import routes
from routes import *

app = Flask(__name__)

app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')
if not app.config['SECRET_KEY']:
    raise RuntimeError('Defina SECRET_KEY no arquivo .env (veja .env)')

# O cookie de sessão não é enviado quando OUTRO site dispara um POST (protege cancelar, editar...)
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = os.environ.get('COOKIE_SEGURO') == '1'


# =========================
# CONSTANTES
# =========================
FUSO = ZoneInfo('America/Sao_Paulo')
FORMATO = '%Y-%m-%dT%H:%M'  # formato de data/hora que a API entende

HORARIOS = [f"{h:02d}:{m:02d}" for h in range(7, 18) for m in (0, 30)]  # 07:00 ... 17:30
HORARIOS_FIM = HORARIOS[1:] + ['18:00']  # filtro "às": 07:30 ... 18:00
DURACOES = [15, 30, 45, 60, 90, 120]  # minutos

DIAS_SEMANA = ['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira',
               'sexta-feira', 'sábado', 'domingo']

STATUS_TEXTO = {'agendada': 'Agendada', 'realizada': 'Realizada',
                'faltou': 'Faltou', 'cancelada': 'Cancelada'}
FILTROS_STATUS = [('ativas', 'Ativas (sem canceladas)'), ('todas', 'Todas'),
                  ('agendada', 'Agendadas'), ('realizada', 'Realizadas'),
                  ('faltou', 'Faltaram'), ('cancelada', 'Canceladas')]

PAPEL_TEXTO = {'admin': 'Administrador', 'secretaria': 'Secretaria', 'medico': 'Médico'}


# =========================
# FUNÇÕES AUXILIARES
# =========================
def agora():
    # O servidor (Render, Vercel, Docker) costuma estar em UTC; a clínica usa o horário de Brasília
    return datetime.now(FUSO).replace(tzinfo=None)


def para_datetime(texto):
    return datetime.strptime(texto, FORMATO)


def para_data(texto):
    """'2026-12-07' -> date. Devolve None se o texto não for uma data."""
    try:
        return datetime.strptime(texto, '%Y-%m-%d').date()
    except (TypeError, ValueError):
        return None


def minutos_entre(inicio, fim):
    return int((para_datetime(fim) - para_datetime(inicio)).total_seconds() // 60)


def destino_seguro(valor, padrao):
    # Só aceita caminho interno do próprio site (evita mandar a pessoa para outro endereço)
    if (valor and valor.startswith('/') and not valor.startswith('//')
            and '\\' not in valor and '\r' not in valor and '\n' not in valor):
        return valor
    return padrao


def opcoes_horarios(atual=None):
    # Se a consulta tiver um horário fora da lista (ex.: 09:15), ele entra para não se perder
    return sorted(set(HORARIOS + ([atual] if atual else [])))


def opcoes_duracoes(atual=None):
    return sorted(set(DURACOES + ([atual] if atual else [])))


@app.template_filter('cpf_mascarado')
def cpf_mascarado(cpf):
    # Na listagem o CPF aparece escondido; o número completo só aparece na edição
    if not cpf:
        return '—'
    return f"•••.•••.{cpf[6:9]}-{cpf[9:]}"


@app.template_filter('texto_duracao')
def texto_duracao(minutos):
    if minutos == 60:
        return '1 hora'
    if minutos > 60 and minutos % 60 == 0:
        return f"{minutos // 60} horas"
    if minutos > 60:
        return f"{minutos // 60}h{minutos % 60:02d}"
    return f"{minutos} min"


@app.context_processor
def dados_comuns():
    return {'papel_texto': PAPEL_TEXTO.get(session.get('papel'), '')}


@app.after_request
def cabecalhos_de_seguranca(response):
    response.headers['X-Frame-Options'] = 'DENY'  # ninguém põe o site dentro de outra página
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'same-origin'
    if request.endpoint != 'static':
        response.headers['Cache-Control'] = 'no-store'  # o botão "voltar" não mostra dados após o logout
    return response


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'token' not in session:
            flash('Você deve entrar com uma conta para acessar o sistema', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def papel_required(*papeis):
    """Só deixa entrar quem tem um dos papéis. A API também confere; aqui é só para avisar com educação."""
    def wrapper(f):
        @wraps(f)
        @login_required
        def decorated_function(*args, **kwargs):
            if session.get('papel') not in papeis:
                flash('Você não tem permissão para acessar essa página', 'error')
                return redirect(url_for('consultas'))
            return f(*args, **kwargs)
        return decorated_function
    return wrapper


def sessao_expirada(resultado):
    # Token vencido (401) ou inválido (422): a pessoa precisa entrar de novo
    return resultado.get('erro') in (401, 422)


def tratar_erro(resultado, destino='consultas'):
    """
    Mostra a mensagem que a API devolveu.
    destino=None mostra uma página de erro (para telas de lista, evita redirecionar em círculo).
    """
    if sessao_expirada(resultado):
        session.clear()
        flash('Sua sessão expirou. Entre novamente.', 'error')
        return redirect(url_for('login'))

    mensagem = resultado.get('mensagem', 'Erro na API')
    if destino is None:
        return render_template('erro.html', mensagem=mensagem), 502

    flash(mensagem, 'error')
    return redirect(url_for(destino))


@app.errorhandler(requests.exceptions.RequestException)
def api_fora_do_ar(e):
    app.logger.warning('Falha ao falar com a API: %s', e)
    if request.path.startswith('/buscar_clientes'):
        return jsonify({'erro': 'API fora do ar'}), 503
    flash('Não foi possível conectar à API. Tente novamente em instantes.', 'error')
    if 'token' in session:
        return render_template('erro.html', mensagem='Não foi possível conectar à API.'), 503
    return render_template('login.html'), 503


@app.errorhandler(404)
def pagina_nao_encontrada(e):
    if 'token' not in session:
        return redirect(url_for('login'))
    return render_template('erro.html', mensagem='Página não encontrada.'), 404


# =========================
# LOGIN
# =========================
@app.route('/')
def index():
    if 'token' in session:
        return redirect(url_for('consultas'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    # Se o usuário clicou no botão "Entrar"
    if request.method == 'POST':
        # Pegando dados do formulário
        email = request.form.get('email', '').strip()
        password = request.form.get('senha', '')

        # Enviando para a API
        user = routes.post_login(email, password)

        # Se o login deu certo (tem token)
        if 'access_token' in user:
            usuario = user['usuario']

            session.clear()
            session['token'] = user['access_token']
            session['username'] = usuario['nome']
            session['papel'] = usuario['papel']
            session['medico_id'] = usuario['medico_id']

            flash(f"Bem-vindo(a), {usuario['nome']}", 'success')
            return redirect(url_for('consultas'))

        # Se o login falhar
        if user.get('erro') == 401:
            flash('Email ou senha inválidos', 'error')
        else:
            flash(user.get('mensagem', 'Erro ao tentar logar'), 'error')
        return render_template('login.html')

    # Quando acessa a página pela primeira vez
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    session.clear()
    flash('Logout realizado com sucesso', 'success')
    return redirect(url_for('login'))


# =========================
# CONSULTAS
# =========================
@app.route('/consultas')
@login_required
def consultas():
    token = session['token']
    hoje = agora().date()

    # Primeira visita (sem nada na URL): de hoje até daqui a 7 dias
    if request.args:
        data_de = request.args.get('data_de', '').strip()
        data_ate = request.args.get('data_ate', '').strip()
    else:
        data_de = hoje.isoformat()
        data_ate = (hoje + timedelta(days=7)).isoformat()

    medico_id = request.args.get('medico_id', '').strip()
    status = request.args.get('status', 'ativas').strip()
    hora_de = request.args.get('hora_de', '').strip()
    hora_ate = request.args.get('hora_ate', '').strip()

    # Valores inválidos (digitados na URL) são ignorados, com aviso
    d_de = para_data(data_de) if data_de else None
    d_ate = para_data(data_ate) if data_ate else None
    if data_de and not d_de:
        flash('Data inicial inválida: o filtro foi ignorado.', 'warning')
        data_de = ''
    if data_ate and not d_ate:
        flash('Data final inválida: o filtro foi ignorado.', 'warning')
        data_ate = ''
    if d_de and d_ate and d_ate < d_de:
        flash('A data final é anterior à inicial: o filtro de data final foi ignorado.', 'warning')
        d_ate, data_ate = None, ''

    if not medico_id.isdecimal() or session['papel'] == 'medico':
        medico_id = ''  # o médico só enxerga a própria agenda (a API garante isso)
    if status not in dict(FILTROS_STATUS):
        status = 'ativas'
    if hora_de not in HORARIOS:
        hora_de = ''
    if hora_ate not in HORARIOS_FIM:
        hora_ate = ''
    if hora_de and hora_ate and hora_ate <= hora_de:
        flash('O horário final precisa ser depois do inicial: o filtro foi ignorado.', 'warning')
        hora_de, hora_ate = '', ''

    # A API recebe só médico e período; status e horário filtramos aqui
    de = f"{d_de.isoformat()}T00:00" if d_de else None
    ate = f"{(d_ate + timedelta(days=1)).isoformat()}T00:00" if d_ate else None

    consultas = get_consultas(token, medico_id, de, ate)
    if 'erro' in consultas:
        return tratar_erro(consultas, None)

    medicos = get_medicos(token)
    if 'erro' in medicos:
        return tratar_erro(medicos, None)
    lista_medicos = medicos['lista_medicos']
    especialidades = {m['id_medico']: m['especialidade'] for m in lista_medicos}

    carregadas = consultas['lista_consultas']
    if len(carregadas) >= 500:
        flash('Há muitas consultas nesse período: mostrando só as 500 primeiras. Reduza o período.', 'warning')

    # Agrupa por dia (a API já devolve em ordem de horário)
    dias = []
    total = 0
    for c in carregadas:
        if status == 'ativas' and c['status'] == 'cancelada':
            continue
        if status not in ('ativas', 'todas') and c['status'] != status:
            continue

        hora = c['inicio'][11:16]
        if hora_de and hora < hora_de:
            continue
        if hora_ate and hora >= hora_ate:
            continue

        c['hora_inicio'] = hora
        c['hora_fim'] = c['fim'][11:16]
        c['duracao'] = minutos_entre(c['inicio'], c['fim'])
        c['status_texto'] = STATUS_TEXTO.get(c['status'], c['status'])
        c['especialidade'] = especialidades.get(c['medico_id'], '')

        dia = c['inicio'][:10]
        if not dias or dias[-1]['data'] != dia:
            d = para_data(dia)
            dias.append({
                'data': dia,
                'titulo': f"{DIAS_SEMANA[d.weekday()].capitalize()}, {d:%d/%m/%Y}",
                'eh_hoje': d == hoje,
                'consultas': [],
            })
        dias[-1]['consultas'].append(c)
        total += 1

    # Atalhos de período (mantêm o médico e o status escolhidos)
    def atalho(texto, inicio, fim):
        link = url_for('consultas', data_de=inicio, data_ate=fim,
                       medico_id=medico_id or None, status=status)
        return {'texto': texto, 'link': link, 'ativo': (data_de, data_ate) == (inicio, fim)}

    amanha = (hoje + timedelta(days=1)).isoformat()
    atalhos = [
        atalho('Hoje', hoje.isoformat(), hoje.isoformat()),
        atalho('Amanhã', amanha, amanha),
        atalho('Próximos 7 dias', hoje.isoformat(), (hoje + timedelta(days=7)).isoformat()),
        atalho('Próximos 30 dias', hoje.isoformat(), (hoje + timedelta(days=30)).isoformat()),
        atalho('Todas', '', ''),
    ]

    # "Nova consulta" já abre com o médico e o dia que a pessoa está olhando
    link_nova = url_for('cadastrar_consulta', medico_id=medico_id or None,
                        data=data_de if data_de and data_de == data_ate else None)

    return render_template(
        'consultas.html',
        dias=dias,
        total=total,
        medicos=lista_medicos,
        filtros={'medico_id': medico_id, 'data_de': data_de, 'data_ate': data_ate,
                 'status': status, 'hora_de': hora_de, 'hora_ate': hora_ate},
        horarios=HORARIOS,
        horarios_fim=HORARIOS_FIM,
        filtros_status=FILTROS_STATUS,
        atalhos=atalhos,
        link_nova=link_nova,
        voltar=request.full_path.rstrip('?'),
    )


@app.route('/consultas/cadastrar', methods=['GET', 'POST'])
@login_required
def cadastrar_consulta():
    token = session['token']

    medicos = get_medicos(token)
    if 'erro' in medicos:
        return tratar_erro(medicos)
    ativos = [m for m in medicos['lista_medicos'] if m['ativo']]

    def mostrar_formulario(form):
        medico_fixo = None
        if session['papel'] == 'medico':
            medico_fixo = next((m for m in ativos if m['id_medico'] == session['medico_id']), None)
        return render_template(
            'cadastrar_consulta.html',
            medicos=ativos,
            medico_fixo=medico_fixo,
            form=form,
            horarios=opcoes_horarios(),
            duracoes=opcoes_duracoes(),
            hoje=agora().date().isoformat(),
        )

    if request.method == 'POST':
        medico_id = request.form.get('medico_id', '')
        if session['papel'] == 'medico':
            medico_id = str(session['medico_id'])  # médico só marca na própria agenda
        cliente_id = request.form.get('cliente_id', '')
        data = request.form.get('data', '')
        hora = request.form.get('hora', '')
        duracao = request.form.get('duracao', '30')
        observacao = request.form.get('observacao', '').strip()

        if not all([medico_id, cliente_id, data, hora]):
            flash('Preencha médico, cliente, data e horário.', 'error')
            return mostrar_formulario(request.form)

        if not (medico_id.isdecimal() and cliente_id.isdecimal() and duracao.isdecimal()):
            flash('Dados inválidos no formulário.', 'error')
            return mostrar_formulario(request.form)

        try:
            inicio = para_datetime(f"{data}T{hora}")
        except ValueError:
            flash('Data ou horário inválido.', 'error')
            return mostrar_formulario(request.form)

        minutos = int(duracao)
        if not 5 <= minutos <= 480:
            flash('Duração inválida.', 'error')
            return mostrar_formulario(request.form)
        fim = inicio + timedelta(minutes=minutos)

        resultado = post_consulta(token, int(medico_id), int(cliente_id),
                                  inicio.strftime(FORMATO), fim.strftime(FORMATO), observacao)

        if 'erro' in resultado:
            if sessao_expirada(resultado):
                return tratar_erro(resultado)
            # Ex.: "O médico já tem consulta nesse horário"
            flash(resultado['mensagem'], 'error')
            return mostrar_formulario(request.form)

        flash('Consulta cadastrada com sucesso!', 'success')
        return redirect(url_for('consultas', data_de=data, data_ate=data,
                                medico_id=medico_id if session['papel'] != 'medico' else None))

    form = {'medico_id': request.args.get('medico_id', ''),
            'data': request.args.get('data', ''),
            'duracao': '30'}
    return mostrar_formulario(form)


@app.route('/consultas/editar/<int:id_consulta>', methods=['GET', 'POST'])
@login_required
def editar_consulta(id_consulta):
    token = session['token']

    consulta = get_consulta_por_id(token, id_consulta)
    if 'erro' in consulta:
        return tratar_erro(consulta)

    medicos = get_medicos(token)
    if 'erro' in medicos:
        return tratar_erro(medicos)
    # Médico inativo só aparece se for o dono desta consulta
    disponiveis = [m for m in medicos['lista_medicos']
                   if m['ativo'] or m['id_medico'] == consulta['medico_id']]

    def mostrar_formulario(form):
        medico_fixo = None
        if session['papel'] == 'medico':
            medico_fixo = next((m for m in disponiveis if m['id_medico'] == session['medico_id']), None)
        return render_template(
            'editar_consulta.html',
            consulta=consulta,
            medicos=disponiveis,
            medico_fixo=medico_fixo,
            form=form,
            horarios=opcoes_horarios(consulta['inicio'][11:16]),
            duracoes=opcoes_duracoes(minutos_entre(consulta['inicio'], consulta['fim'])),
            status_opcoes=list(STATUS_TEXTO.items()),
        )

    if request.method == 'POST':
        medico_id = request.form.get('medico_id', '')
        if session['papel'] == 'medico':
            medico_id = str(session['medico_id'])
        cliente_id = request.form.get('cliente_id', '')
        data = request.form.get('data', '')
        hora = request.form.get('hora', '')
        duracao = request.form.get('duracao', '')
        status = request.form.get('status', '')
        observacao = request.form.get('observacao', '').strip()

        if not all([medico_id, cliente_id, data, hora, duracao, status]):
            flash('Preencha todos os campos.', 'error')
            return mostrar_formulario(request.form)

        if not (medico_id.isdecimal() and cliente_id.isdecimal() and duracao.isdecimal()):
            flash('Dados inválidos no formulário.', 'error')
            return mostrar_formulario(request.form)

        try:
            inicio = para_datetime(f"{data}T{hora}")
        except ValueError:
            flash('Data ou horário inválido.', 'error')
            return mostrar_formulario(request.form)

        minutos = int(duracao)
        if not 5 <= minutos <= 480:
            flash('Duração inválida.', 'error')
            return mostrar_formulario(request.form)
        fim = inicio + timedelta(minutes=minutos)

        resultado = put_editar_consulta(token, id_consulta, int(medico_id), int(cliente_id),
                                        inicio.strftime(FORMATO), fim.strftime(FORMATO),
                                        status, observacao)

        if 'erro' in resultado:
            if sessao_expirada(resultado):
                return tratar_erro(resultado)
            flash(resultado['mensagem'], 'error')
            return mostrar_formulario(request.form)

        flash('Consulta editada com sucesso!', 'success')
        return redirect(url_for('consultas', data_de=data, data_ate=data,
                                medico_id=medico_id if session['papel'] != 'medico' else None,
                                status='todas'))

    form = {
        'medico_id': str(consulta['medico_id']),
        'cliente_id': str(consulta['cliente_id']),
        'cliente_nome': consulta['cliente_nome'],
        'data': consulta['inicio'][:10],
        'hora': consulta['inicio'][11:16],
        'duracao': str(minutos_entre(consulta['inicio'], consulta['fim'])),
        'status': consulta['status'],
        'observacao': consulta['observacao'] or '',
    }
    return mostrar_formulario(form)


@app.route('/consultas/cancelar/<int:id_consulta>', methods=['POST'])
@login_required
def cancelar_consulta(id_consulta):
    resultado = put_cancelar_consulta(session['token'], id_consulta)
    voltar = destino_seguro(request.form.get('voltar'), url_for('consultas'))

    if 'erro' in resultado:
        if sessao_expirada(resultado):
            return tratar_erro(resultado)
        flash(resultado['mensagem'], 'error')
        return redirect(voltar)

    flash('Consulta cancelada. O horário está livre novamente.', 'success')
    return redirect(voltar)


# Busca de clientes para o campo de escolha do formulário de consulta (o JavaScript chama esta rota)
@app.route('/buscar_clientes')
def buscar_clientes():
    if 'token' not in session:
        return jsonify({'erro': 'Sem login'}), 401

    resultado = get_clientes(session['token'], request.args.get('nome', '').strip())
    if 'erro' in resultado:
        status = 401 if sessao_expirada(resultado) else 502
        return jsonify({'erro': resultado['mensagem']}), status

    return jsonify(resultado)


# =========================
# CLIENTES
# =========================
@app.route('/clientes')
@login_required
def clientes():
    nome = request.args.get('nome', '').strip()

    clientes = get_clientes(session['token'], nome)
    if 'erro' in clientes:
        return tratar_erro(clientes, None)

    lista = clientes['lista_clientes']
    if len(lista) >= 100:
        flash('Mostrando os 100 primeiros clientes. Use a busca por nome para achar os demais.', 'warning')

    return render_template('clientes.html', clientes=lista, nome=nome)


@app.route('/clientes/cadastrar', methods=['GET', 'POST'])
@login_required
def cadastrar_cliente():
    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        telefone = request.form.get('telefone', '').strip()
        cpf = request.form.get('cpf', '').strip()
        proximo = request.form.get('proximo', '')

        if not all([nome, telefone]):
            flash('Preencha nome e telefone.', 'error')
            return render_template('cadastrar_cliente.html', form=request.form)

        resultado = post_cliente(session['token'], nome, telefone, cpf)

        if 'erro' in resultado:
            if sessao_expirada(resultado):
                return tratar_erro(resultado)
            flash(resultado['mensagem'], 'error')
            return render_template('cadastrar_cliente.html', form=request.form)

        flash('Cliente cadastrado com sucesso!', 'success')
        # Veio da tela de nova consulta: volta para ela
        if proximo == 'consulta':
            return redirect(url_for('cadastrar_consulta'))
        return redirect(url_for('clientes'))

    return render_template('cadastrar_cliente.html', form={'proximo': request.args.get('proximo', '')})


@app.route('/clientes/editar/<int:id_cliente>', methods=['GET', 'POST'])
@login_required
def editar_cliente(id_cliente):
    token = session['token']

    cliente = get_cliente_por_id(token, id_cliente)
    if 'erro' in cliente:
        return tratar_erro(cliente, 'clientes')

    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        telefone = request.form.get('telefone', '').strip()
        cpf = request.form.get('cpf', '').strip()

        if not all([nome, telefone]):
            flash('Preencha nome e telefone.', 'error')
            return render_template('editar_cliente.html', cliente=cliente, form=request.form)

        resultado = put_editar_cliente(token, id_cliente, nome, telefone, cpf)

        if 'erro' in resultado:
            if sessao_expirada(resultado):
                return tratar_erro(resultado)
            flash(resultado['mensagem'], 'error')
            return render_template('editar_cliente.html', cliente=cliente, form=request.form)

        flash('Cliente editado com sucesso!', 'success')
        return redirect(url_for('clientes'))

    form = {'nome': cliente['nome'], 'telefone': cliente['telefone'], 'cpf': cliente['cpf'] or ''}
    return render_template('editar_cliente.html', cliente=cliente, form=form)


# =========================
# MÉDICOS
# =========================
@app.route('/medicos')
@login_required
def medicos():
    medicos = get_medicos(session['token'])
    if 'erro' in medicos:
        return tratar_erro(medicos, None)

    return render_template('medicos.html', medicos=medicos['lista_medicos'])


@app.route('/medicos/cadastrar', methods=['GET', 'POST'])
@papel_required('admin', 'secretaria')
def cadastrar_medico():
    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        especialidade = request.form.get('especialidade', '').strip()
        crm = request.form.get('crm', '').strip()

        if not all([nome, especialidade]):
            flash('Preencha nome e especialidade.', 'error')
            return render_template('cadastrar_medico.html', form=request.form)

        resultado = post_medico(session['token'], nome, especialidade, crm)

        if 'erro' in resultado:
            if sessao_expirada(resultado):
                return tratar_erro(resultado)
            flash(resultado['mensagem'], 'error')
            return render_template('cadastrar_medico.html', form=request.form)

        flash('Médico cadastrado com sucesso!', 'success')
        return redirect(url_for('medicos'))

    return render_template('cadastrar_medico.html', form={})


@app.route('/medicos/editar/<int:id_medico>', methods=['GET', 'POST'])
@papel_required('admin', 'secretaria')
def editar_medico(id_medico):
    token = session['token']

    medico = get_medico_por_id(token, id_medico)
    if 'erro' in medico:
        return tratar_erro(medico, 'medicos')

    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        especialidade = request.form.get('especialidade', '').strip()
        crm = request.form.get('crm', '').strip()
        ativo = request.form.get('ativo') == 'on'

        if not all([nome, especialidade]):
            flash('Preencha nome e especialidade.', 'error')
            return render_template('editar_medico.html', medico=medico, form=request.form)

        resultado = put_editar_medico(token, id_medico, nome, especialidade, crm, ativo)

        if 'erro' in resultado:
            if sessao_expirada(resultado):
                return tratar_erro(resultado)
            flash(resultado['mensagem'], 'error')
            return render_template('editar_medico.html', medico=medico, form=request.form)

        flash('Médico editado com sucesso!', 'success')
        return redirect(url_for('medicos'))

    form = {'nome': medico['nome'], 'especialidade': medico['especialidade'],
            'crm': medico['crm'] or '', 'ativo': 'on' if medico['ativo'] else ''}
    return render_template('editar_medico.html', medico=medico, form=form)


# =========================
# HORÁRIOS LIVRES (o JavaScript do formulário de consulta chama esta rota)
# =========================
@app.route('/horarios_livres')
def horarios_livres():
    if 'token' not in session:
        return jsonify({'erro': 'Sem login'}), 401

    medico_id = request.args.get('medico_id', '')
    if session['papel'] == 'medico':
        medico_id = str(session['medico_id'])
    data = request.args.get('data', '')
    duracao = request.args.get('duracao', '30')
    ignorar = request.args.get('ignorar_consulta', '')

    if not (medico_id.isdecimal() and duracao.isdecimal() and para_data(data)
            and (not ignorar or ignorar.isdecimal())):
        return jsonify({'erro': 'Parâmetros inválidos'}), 400

    resultado = get_horarios(session['token'], medico_id, data, duracao, ignorar or None)
    if 'erro' in resultado:
        status = 401 if sessao_expirada(resultado) else 502
        return jsonify({'erro': resultado['mensagem']}), status

    return jsonify(resultado)


# =========================
# BLOQUEIOS (feriados, recessos, férias, folgas)
# =========================
@app.route('/bloqueios')
@login_required
def bloqueios():
    token = session['token']
    mostrar_passados = request.args.get('passados') == '1'

    resultado = get_bloqueios(token)
    if 'erro' in resultado:
        return tratar_erro(resultado, None)

    medicos = get_medicos(token)
    if 'erro' in medicos:
        return tratar_erro(medicos, None)
    nomes = {m['id_medico']: m['nome'] for m in medicos['lista_medicos']}

    hoje = agora()
    lista = []
    for b in resultado['lista_bloqueios']:
        b['ja_passou'] = para_datetime(b['fim']) <= hoje
        if b['ja_passou'] and not mostrar_passados:
            continue
        b['quem'] = nomes.get(b['medico_id'], f"Médico #{b['medico_id']}") if b['medico_id'] else 'Clínica toda'
        b['periodo'] = periodo_texto(b['inicio'], b['fim'])
        lista.append(b)

    return render_template('bloqueios.html', bloqueios=lista, mostrar_passados=mostrar_passados)


def periodo_texto(inicio, fim):
    """'25/12/2026' ou '20/12/2026 até 05/01/2027' (bloqueios de dia inteiro); com hora, se não for dia inteiro."""
    i, f = para_datetime(inicio), para_datetime(fim)
    if i.time() == f.time() == datetime.min.time():
        ultimo = (f - timedelta(days=1)).date()
        if ultimo == i.date():
            return f"{i:%d/%m/%Y}"
        return f"{i:%d/%m/%Y} até {ultimo:%d/%m/%Y}"
    return f"{i:%d/%m/%Y %H:%M} até {f:%d/%m/%Y %H:%M}"


@app.route('/bloqueios/cadastrar', methods=['GET', 'POST'])
@papel_required('admin', 'secretaria')
def cadastrar_bloqueio():
    token = session['token']

    medicos = get_medicos(token)
    if 'erro' in medicos:
        return tratar_erro(medicos, 'bloqueios')
    ativos = [m for m in medicos['lista_medicos'] if m['ativo']]

    def mostrar_formulario(form, conflitos=None):
        return render_template('cadastrar_bloqueio.html', medicos=ativos, form=form, conflitos=conflitos or [])

    if request.method == 'POST':
        medico_id = request.form.get('medico_id', '')
        data_de = request.form.get('data_de', '')
        data_ate = request.form.get('data_ate', '') or data_de
        motivo = request.form.get('motivo', '').strip()

        if not all([data_de, motivo]):
            flash('Preencha a data e o motivo.', 'error')
            return mostrar_formulario(request.form)

        if medico_id and not medico_id.isdecimal():
            flash('Dados inválidos no formulário.', 'error')
            return mostrar_formulario(request.form)

        d_de, d_ate = para_data(data_de), para_data(data_ate)
        if not d_de or not d_ate:
            flash('Data inválida.', 'error')
            return mostrar_formulario(request.form)
        if d_ate < d_de:
            flash('A data final não pode ser antes da inicial.', 'error')
            return mostrar_formulario(request.form)

        # Dia inteiro: da 00:00 do primeiro dia até a 00:00 do dia seguinte ao último
        inicio = f"{d_de.isoformat()}T00:00"
        fim = f"{(d_ate + timedelta(days=1)).isoformat()}T00:00"

        resultado = post_bloqueio(token, inicio, fim, motivo, int(medico_id) if medico_id else None)

        if 'erro' in resultado:
            if sessao_expirada(resultado):
                return tratar_erro(resultado)
            flash(resultado['mensagem'], 'error')
            # 409: a API devolve as consultas que estão no caminho
            conflitos = resultado.get('dados', {}).get('consultas', [])
            for c in conflitos:
                c['dia'] = f"{c['inicio'][8:10]}/{c['inicio'][5:7]}/{c['inicio'][:4]}"
                c['hora_inicio'] = c['inicio'][11:16]
            return mostrar_formulario(request.form, conflitos)

        flash('Bloqueio cadastrado com sucesso!', 'success')
        return redirect(url_for('bloqueios'))

    return mostrar_formulario({})


@app.route('/bloqueios/excluir/<int:id_bloqueio>', methods=['POST'])
@papel_required('admin', 'secretaria')
def excluir_bloqueio(id_bloqueio):
    resultado = delete_bloqueio(session['token'], id_bloqueio)

    if 'erro' in resultado:
        if sessao_expirada(resultado):
            return tratar_erro(resultado)
        flash(resultado['mensagem'], 'error')
    else:
        flash('Bloqueio removido. Os horários estão livres novamente.', 'success')
    return redirect(url_for('bloqueios'))


# =========================
# USUÁRIOS (só admin)
# =========================
@app.route('/usuarios')
@papel_required('admin')
def usuarios():
    token = session['token']

    resultado = get_usuarios(token)
    if 'erro' in resultado:
        return tratar_erro(resultado, None)

    medicos = get_medicos(token)
    if 'erro' in medicos:
        return tratar_erro(medicos, None)
    nomes = {m['id_medico']: m['nome'] for m in medicos['lista_medicos']}

    lista = resultado['lista_usuarios']
    for u in lista:
        u['papel_texto'] = PAPEL_TEXTO.get(u['papel'], u['papel'])
        u['medico_nome'] = nomes.get(u['medico_id'], '')

    return render_template('usuarios.html', usuarios=lista)


def formulario_usuario(template, form, extra=None):
    medicos = get_medicos(session['token'])
    lista = medicos.get('lista_medicos', []) if 'erro' not in medicos else []
    return render_template(template, medicos=lista, papeis=list(PAPEL_TEXTO.items()), form=form, **(extra or {}))


@app.route('/usuarios/cadastrar', methods=['GET', 'POST'])
@papel_required('admin')
def cadastrar_usuario():
    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        email = request.form.get('email', '').strip()
        senha = request.form.get('senha', '')
        papel = request.form.get('papel', '')
        medico_id = request.form.get('medico_id', '')

        if not all([nome, email, senha, papel]) or (papel == 'medico' and not medico_id):
            flash('Preencha todos os campos (para médico, escolha também o médico).', 'error')
            return formulario_usuario('cadastrar_usuario.html', request.form)

        if papel not in PAPEL_TEXTO or (medico_id and not medico_id.isdecimal()):
            flash('Dados inválidos no formulário.', 'error')
            return formulario_usuario('cadastrar_usuario.html', request.form)

        if len(senha) < 8:
            flash('A senha precisa ter pelo menos 8 caracteres.', 'error')
            return formulario_usuario('cadastrar_usuario.html', request.form)

        resultado = post_usuario(session['token'], nome, email, senha, papel,
                                 int(medico_id) if medico_id else None)

        if 'erro' in resultado:
            if sessao_expirada(resultado):
                return tratar_erro(resultado)
            flash(resultado['mensagem'], 'error')
            return formulario_usuario('cadastrar_usuario.html', request.form)

        flash('Usuário cadastrado com sucesso!', 'success')
        return redirect(url_for('usuarios'))

    return formulario_usuario('cadastrar_usuario.html', {})


@app.route('/usuarios/editar/<int:id_usuario>', methods=['GET', 'POST'])
@papel_required('admin')
def editar_usuario(id_usuario):
    token = session['token']

    usuario = get_usuario_por_id(token, id_usuario)
    if 'erro' in usuario:
        return tratar_erro(usuario, 'usuarios')

    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        email = request.form.get('email', '').strip()
        senha = request.form.get('senha', '')
        papel = request.form.get('papel', '')
        medico_id = request.form.get('medico_id', '')
        ativo = request.form.get('ativo') == 'on'

        if not all([nome, email, papel]) or (papel == 'medico' and not medico_id):
            flash('Preencha nome, e-mail e papel (para médico, escolha também o médico).', 'error')
            return formulario_usuario('editar_usuario.html', request.form, {'usuario': usuario})

        if papel not in PAPEL_TEXTO or (medico_id and not medico_id.isdecimal()):
            flash('Dados inválidos no formulário.', 'error')
            return formulario_usuario('editar_usuario.html', request.form, {'usuario': usuario})

        if senha and len(senha) < 8:
            flash('A nova senha precisa ter pelo menos 8 caracteres.', 'error')
            return formulario_usuario('editar_usuario.html', request.form, {'usuario': usuario})

        resultado = put_editar_usuario(token, id_usuario, nome, email, papel, ativo,
                                       int(medico_id) if medico_id else None, senha)

        if 'erro' in resultado:
            if sessao_expirada(resultado):
                return tratar_erro(resultado)
            flash(resultado['mensagem'], 'error')
            return formulario_usuario('editar_usuario.html', request.form, {'usuario': usuario})

        flash('Usuário editado com sucesso!', 'success')
        return redirect(url_for('usuarios'))

    form = {'nome': usuario['nome'], 'email': usuario['email'], 'papel': usuario['papel'],
            'medico_id': str(usuario['medico_id'] or ''), 'ativo': 'on' if usuario['ativo'] else ''}
    return formulario_usuario('editar_usuario.html', form, {'usuario': usuario})


if __name__ == '__main__':
    # A API usa a porta 5000, então o site fica na 5001
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1', port=5001)
