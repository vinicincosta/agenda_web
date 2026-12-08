import os

import requests
from dotenv import load_dotenv

load_dotenv()

# Endereço da API (troque no arquivo .env, não aqui)
url = os.environ.get('API_URL', 'http://localhost:5000')

# Segundos que o site espera pela API antes de desistir
TIMEOUT = 10


def cabecalho(token_):
    # Toda rota da API, menos o /login, exige o token
    return {'Authorization': f'Bearer {token_}'}


def resposta(response):
    """
    Padroniza o que a API devolveu:
      - deu certo (2xx): devolve o JSON da API
      - deu errado: devolve {'erro': código HTTP, 'mensagem': texto que a API mandou}
    Assim o app.py só precisa perguntar: 'erro' in resultado
    """
    try:
        dados = response.json()
    except ValueError:
        dados = {}
    if not isinstance(dados, dict):
        dados = {}

    if response.ok:
        return dados

    # A API manda {"error": "..."}; o JWT manda {"msg": "..."}
    mensagem = dados.get('error') or dados.get('msg') or 'Erro ao falar com a API'
    # 'dados' guarda a resposta completa (ex.: a lista de consultas que impedem um bloqueio)
    return {'erro': response.status_code, 'mensagem': mensagem, 'dados': dados}


# get

def get_horarios(token_, medico_id, data, duracao=30, ignorar_consulta=None):
    params = {'data': data, 'duracao': duracao}
    if ignorar_consulta:
        params['ignorar_consulta'] = ignorar_consulta
    response = requests.get(f"{url}/medicos/{medico_id}/horarios",
        params=params, headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


def get_bloqueios(token_):
    response = requests.get(f"{url}/bloqueios", headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


def get_usuarios(token_):
    response = requests.get(f"{url}/usuarios", headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


def get_usuario_por_id(token_, id_usuario):
    # A API não tem GET de um usuário só: procuramos na lista
    usuarios = get_usuarios(token_)
    if 'erro' in usuarios:
        return usuarios
    for u in usuarios['lista_usuarios']:
        if u['id_usuario'] == id_usuario:
            return u
    return {'erro': 404, 'mensagem': 'Usuário não encontrado'}


def get_consultas(token_, medico_id=None, de=None, ate=None):
    params = {}
    if medico_id:
        params['medico_id'] = medico_id
    if de:
        params['de'] = de
    if ate:
        params['ate'] = ate
    response = requests.get(f"{url}/consultas", params=params,
                            headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


def get_consulta_por_id(token_, id_consulta):
    response = requests.get(f"{url}/consultas/{id_consulta}",
                            headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


def get_medicos(token_):
    response = requests.get(f"{url}/medicos", headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


def get_medico_por_id(token_, id_medico):
    # A API não tem "buscar médico por id"; a lista de médicos é pequena, então procuramos nela
    medicos = get_medicos(token_)
    if 'erro' in medicos:
        return medicos
    for medico in medicos['lista_medicos']:
        if medico['id_medico'] == id_medico:
            return medico
    return {'erro': 404, 'mensagem': 'Médico não encontrado'}


def get_clientes(token_, nome=None):
    params = {'nome': nome} if nome else {}
    response = requests.get(f"{url}/clientes", params=params,
                            headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


def get_cliente_por_id(token_, id_cliente):
    response = requests.get(f"{url}/clientes/{id_cliente}",
                            headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


# post

def post_login(email, password):
    response = requests.post(f"{url}/login",
                             json={"email": email, "senha": password}, timeout=TIMEOUT)
    return resposta(response)


def post_consulta(token_, medico_id, cliente_id, inicio, fim, observacao):
    response = requests.post(f"{url}/consultas",
        json={
            "medico_id": medico_id,
            "cliente_id": cliente_id,
            "inicio": inicio,
            "fim": fim,
            "observacao": observacao,
        },
        headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


def post_cliente(token_, nome, telefone, cpf):
    response = requests.post(f"{url}/clientes",
        json={
            "nome": nome,
            "telefone": telefone,
            "cpf": cpf,
        },
        headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


def post_medico(token_, nome, especialidade, crm):
    response = requests.post(f"{url}/medicos",
        json={
            "nome": nome,
            "especialidade": especialidade,
            "crm": crm,
        },
        headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


# put

def put_editar_consulta(token_, id_consulta, medico_id, cliente_id, inicio, fim, status, observacao):
    response = requests.put(f"{url}/consultas/{id_consulta}",
        json={
            "medico_id": medico_id,
            "cliente_id": cliente_id,
            "inicio": inicio,
            "fim": fim,
            "status": status,
            "observacao": observacao,
        },
        headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


def put_cancelar_consulta(token_, id_consulta):
    # Consulta não é apagada: ela vira "cancelada" e o horário fica livre
    response = requests.put(f"{url}/consultas/{id_consulta}",
        json={"status": "cancelada"},
        headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


def put_editar_cliente(token_, id_cliente, nome, telefone, cpf):
    response = requests.put(f"{url}/clientes/{id_cliente}",
        json={
            "nome": nome,
            "telefone": telefone,
            "cpf": cpf,
        },
        headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


def put_editar_medico(token_, id_medico, nome, especialidade, crm, ativo):
    response = requests.put(f"{url}/medicos/{id_medico}",
        json={
            "nome": nome,
            "especialidade": especialidade,
            "crm": crm,
            "ativo": ativo,
        },
        headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


# post

def post_bloqueio(token_, inicio, fim, motivo, medico_id=None):
    corpo = {"inicio": inicio, "fim": fim, "motivo": motivo}
    if medico_id:
        corpo["medico_id"] = medico_id  # sem médico = clínica toda
    response = requests.post(f"{url}/bloqueios", json=corpo,
        headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


def post_usuario(token_, nome, email, senha, papel, medico_id=None):
    corpo = {"nome": nome, "email": email, "senha": senha, "papel": papel}
    if papel == 'medico':
        corpo["medico_id"] = medico_id
    response = requests.post(f"{url}/usuarios", json=corpo,
        headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


# put

def put_editar_usuario(token_, id_usuario, nome, email, papel, ativo, medico_id=None, senha=None):
    corpo = {"nome": nome, "email": email, "papel": papel, "ativo": ativo}
    if papel == 'medico':
        corpo["medico_id"] = medico_id
    if senha:
        corpo["senha"] = senha  # só vai se a pessoa digitou uma nova
    response = requests.put(f"{url}/usuarios/{id_usuario}", json=corpo,
        headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)


# delete

def delete_bloqueio(token_, id_bloqueio):
    response = requests.delete(f"{url}/bloqueios/{id_bloqueio}",
        headers=cabecalho(token_), timeout=TIMEOUT)
    return resposta(response)

