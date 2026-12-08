# Agenda da Clínica — Web (Flask)

Front-end que consome a API de agendamento. Mesma estrutura do Biblioteca_Web:
`app.py` (rotas + Jinja) e `routes.py` (chamadas `requests` à API).

## Rodar
```
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt
copy .env.example .env            # e preencha SECRET_KEY
python app.py                     # site em http://127.0.0.1:5001 (API deve estar na 5000)
```
SECRET_KEY: `python -c "import secrets;print(secrets.token_hex(32))"`.
Em produção (HTTPS): `COOKIE_SEGURO=1` e `FLASK_DEBUG=0`.

**IMPORTANTE:** substitua na API os arquivos `routes/clientes_routes.py` (ganhou `GET /clientes/<id>`) e `routes/medicos_routes.py` (ganhou `GET /medicos/<id>/horarios`, que alimenta a grade de horários livres).

## Estrutura
- `app.py` — rotas, login, filtros, validação dos formulários
- `routes.py` — `get_*`, `post_*`, `put_*` (uma função por endpoint da API)
- `templates/` — `consultas.html` (cards), formulários `cadastrar_*`/`editar_*`
- `static/style.css` (+ acréscimos no fim), `consultas.js` (busca rápida), `cliente_picker.js` (escolha de cliente), `horarios.js` (grade de horários livres), `usuario_form.js`

## Onde mexer
- Horários/durações/status: constantes no topo do `app.py`
- Nova tela: função em `routes.py` + rota em `app.py` + template
- Cores dos cards: `.card-consulta.status-*` no `style.css`

## Diferenças em relação ao Biblioteca_Web (propositais)
- Token fica na sessão do servidor; sem `print` de senha; `SECRET_KEY` vem do `.env`
- `timeout` em toda chamada; mensagem de erro da API é exibida (ex.: "médico já tem consulta nesse horário")
- Cancelar é POST (não link GET); redirecionamento `voltar` validado
- 401/422 da API = sessão expirada → volta ao login

## Telas
Login · Consultas (cards, filtros, nova/editar/cancelar, grade de horários livres) · Clientes · Médicos · Bloqueios (feriado/recesso da clínica ou férias/folga de um médico; dia inteiro) · Usuários (só admin).

## Limites conhecidos
- Bloqueios são de dia inteiro (a API aceita hora parcial; a tela não oferece).
- Não dá para bloquear um período que já tem consultas: a tela lista as consultas para remarcar/cancelar antes.
- Usuário e médico não são excluídos, só desativados.
