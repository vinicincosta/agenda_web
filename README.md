# Agenda da Clínica — Web

Interface web do sistema de agendamento de consultas. É um front em **Flask + Jinja** que consome a [API de agendamento](https://github.com/vinicincosta/api_agendamento): o site não acessa o banco diretamente, tudo passa pela API.

A secretária cadastra as consultas dos clientes; cada médico tem login próprio e vê só a sua agenda.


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
- 
## Telas
-> Login

<img width="1019" height="659" alt="img Login" src="https://github.com/user-attachments/assets/72897096-736d-47a2-aa82-7afe2ecd64ce" />

-> Cadastro Consultas
<img width="1600" height="770" alt="img Nova Consulta" src="https://github.com/user-attachments/assets/05570f73-9a2f-4bc0-8b77-8042decd67ac" />

-> Cards listagem de consultas
<img width="1600" height="692" alt="img lista Consultas" src="https://github.com/user-attachments/assets/9f1a913f-196b-4229-a1a9-e60e447c640b" />

-> Lista Clientes
<img width="1600" height="687" alt="Img Lista Clientes" src="https://github.com/user-attachments/assets/6a890c6f-b23d-4201-aff1-f41044972c7c" />

-> Cadastrando Bloqueio
<img width="1600" height="772" alt="Img novo Bloqueio" src="https://github.com/user-attachments/assets/84551f0f-7b88-4225-938a-80383246660d" />

-> Cards listagem de bloqueios
<img width="1600" height="547" alt="img lista bloqueios" src="https://github.com/user-attachments/assets/76f62b1d-1abe-492f-a4fe-4ce8710aab7b" />

-> Lista Usuários
<img width="1600" height="573" alt="img lista Usuários" src="https://github.com/user-attachments/assets/e92f680c-6740-4721-901a-f572a0c2547f" />

-> Lista médicos
<img width="1600" height="563" alt="img lista médicos" src="https://github.com/user-attachments/assets/eea75747-4263-410f-a810-d539e68a5e01" />







## Autor

Vinícius — [github.com/vinicincosta](https://github.com/vinicincosta)
