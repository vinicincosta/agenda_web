# Agenda da Clínica — Web

Interface web do sistema de agendamento de consultas. É um front em **Flask + Jinja** que consome a [API de agendamento](https://github.com/vinicincosta/api_agendamento): o site não acessa o banco diretamente, tudo passa pela API.

A secretária cadastra as consultas dos clientes; cada médico tem login próprio e vê só a sua agenda.

![Consultas em cards](docs/img/02-consultas.png)

## Telas

| Tela | O que faz |
|---|---|
| **Login** | entrada por e-mail e senha |
| **Consultas** | cards agrupados por dia, com filtros por médico, período, horário e status; busca rápida por cliente; atalhos (hoje, amanhã, 7 e 30 dias) |
| **Nova / editar consulta** | escolha do cliente por busca, grade de **horários livres** do médico no dia, aviso de fim de semana |
| **Cancelar consulta** | muda o status para cancelada e libera o horário |
| **Clientes** | listagem com busca, cadastro e edição (CPF mascarado na lista) |
| **Médicos** | listagem, cadastro, edição e ativação/desativação |
| **Bloqueios** | feriados e recessos (clínica toda) ou férias e folgas (um médico) |
| **Usuários** | logins do sistema (somente administrador) |

Os menus mudam conforme o papel (`admin`, `secretaria` ou `medico`). O médico só enxerga a própria agenda.

## Capturas de tela

**Login**

![Login](docs/img/01-login.png)

**Nova consulta, com a grade de horários livres do médico** (os horários cinza já estão ocupados ou bloqueados)

![Nova consulta](docs/img/03-nova-consulta.png)

**Clientes**

![Clientes](docs/img/04-clientes.png)

**Médicos**

![Médicos](docs/img/05-medicos.png)

**Bloqueios de agenda**

![Bloqueios](docs/img/06-bloqueios.png)

**Usuários (administrador)**

![Usuários](docs/img/07-usuarios.png)

**No celular**

<img src="docs/img/08-consultas-celular.png" alt="Consultas no celular" width="320">

> As telas usam dados fictícios.

## Tecnologias

- Python 3 e Flask (templates Jinja)
- `requests` para falar com a API
- HTML, CSS, Bootstrap 5 e JavaScript
- API em Flask + MySQL (Docker) — veja o repositório da API

## Como funciona

```
Navegador  →  agenda_web (Flask, porta 5001)  →  API (Flask, porta 5000)  →  MySQL (Docker, porta 3306)
```

O token de login fica na sessão do servidor, nunca no navegador. As rotas do `app.py` chamam as funções do `routes.py`, que fazem as requisições à API.

## Estrutura

```
agenda_web/                       # raiz do repositório
├── README.md
├── docs/img/                     # capturas de tela do README
└── agenda_web/                   # o projeto
    ├── app.py                    # rotas, login, filtros, validação dos formulários
    ├── routes.py                 # funções get_*/post_*/put_*/delete_* que chamam a API
    ├── templates/                # páginas Jinja (consultas em cards, formulários...)
    ├── static/
    │   ├── style.css
    │   ├── consultas.js          # busca rápida e confirmação ao cancelar
    │   ├── cliente_picker.js     # escolha de cliente com busca na API
    │   ├── horarios.js           # grade de horários livres
    │   └── usuario_form.js
    ├── requirements.txt
    └── .env.example
```

## Pré-requisitos

1. **Docker Desktop** aberto, com o banco da agenda rodando (container MySQL do projeto da API)
2. **API de agendamento** rodando em `http://127.0.0.1:5000`, com um usuário administrador criado
3. Python 3.10 ou superior

Subindo o banco e a API (no repositório da API):

```
docker compose up -d db
python app.py
```

## Como rodar o site

```
cd agenda_web                    # entre na pasta do projeto (a que tem o app.py)
python -m venv .venv
.venv\Scripts\activate           # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # Linux/Mac: cp .env.example .env
python app.py
```

Acesse `http://127.0.0.1:5001`.

> Se o VS Code acusar `No module named 'requests'`, o `pip install` foi feito em outro ambiente. Use `python -m pip install -r requirements.txt` com o `.venv` ativo e selecione esse interpretador (`Ctrl+Shift+P` → *Python: Select Interpreter*).

## Variáveis de ambiente (`.env`)

| Variável | Descrição |
|---|---|
| `API_URL` | endereço da API, ex.: `http://localhost:5000` |
| `SECRET_KEY` | **obrigatória.** Gere com `python -c "import secrets; print(secrets.token_hex(32))"` e cole depois do `=`, sem aspas |
| `COOKIE_SEGURO` | `0` em desenvolvimento; `1` quando o site estiver em HTTPS |
| `FLASK_DEBUG` | `1` só em desenvolvimento; nunca em produção |

O `.env` não deve ser enviado ao GitHub (já está no `.gitignore`).

## Segurança

- Token e `SECRET_KEY` fora do código; cookie de sessão com `SameSite=Lax`
- Cancelamento por POST (não por link) e redirecionamentos validados
- Conteúdo escapado nos templates e montado com `textContent` no JavaScript
- Timeout em todas as chamadas à API; sessão expirada leva de volta ao login
- Mensagens de erro da API exibidas ao usuário (ex.: "o médico já tem consulta nesse horário")

## Limites conhecidos

- Bloqueios são de dia inteiro (a API aceita horário parcial; a tela ainda não)
- Usuários e médicos não são excluídos, apenas desativados, para preservar o histórico
- Não há tela de agenda semanal por médico, apenas a lista em cards

## Autor

Vinícius — [github.com/vinicincosta](https://github.com/vinicincosta)
