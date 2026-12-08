// Formulário de consulta: escolher cliente buscando na API e avisar se a data cai no fim de semana
(function () {
    var busca = document.getElementById('cliente-busca');
    var campoId = document.getElementById('cliente-id');
    var lista = document.getElementById('cliente-resultados');
    var info = document.getElementById('cliente-info');
    var form = document.getElementById('form-consulta');
    var temporizador = null;
    var contador = 0;

    function marcar(texto, ok) {
        info.textContent = texto;
        info.className = 'picker-info' + (ok ? ' ok' : '');
    }

    function escolher(opt) {
        campoId.value = opt.value;
        busca.value = opt.dataset.nome;
        lista.hidden = true;
        marcar('Cliente selecionado.', true);
    }

    function buscar() {
        var termo = busca.value.trim();
        if (termo.length < 2) { lista.hidden = true; return; }

        var minha = ++contador;  // ignora respostas antigas que cheguem atrasadas
        fetch(busca.dataset.url + '?nome=' + encodeURIComponent(termo), { credentials: 'same-origin' })
            .then(function (r) {
                if (r.status === 401) { window.location = '/login'; return null; }
                return r.json();
            })
            .then(function (dados) {
                if (!dados || minha !== contador) { return; }
                if (dados.erro) { marcar(dados.erro, false); return; }

                lista.innerHTML = '';
                dados.lista_clientes.forEach(function (c) {
                    // textContent / Option: o nome nunca é interpretado como HTML
                    var opt = new Option(c.nome + ' — ' + c.telefone, c.id_cliente);
                    opt.dataset.nome = c.nome;
                    lista.appendChild(opt);
                });
                lista.hidden = dados.lista_clientes.length === 0;
                marcar(dados.lista_clientes.length ? 'Clique no cliente na lista.' : 'Nenhum cliente com esse nome.', false);
            })
            .catch(function () { marcar('Não foi possível buscar clientes agora.', false); });
    }

    if (busca) {
        busca.addEventListener('input', function () {
            campoId.value = '';  // mudou o texto: precisa escolher de novo
            clearTimeout(temporizador);
            temporizador = setTimeout(buscar, 300);
        });
        lista.addEventListener('change', function () { if (lista.selectedOptions[0]) { escolher(lista.selectedOptions[0]); } });
        lista.addEventListener('click', function (e) { if (e.target.tagName === 'OPTION') { escolher(e.target); } });
        form.addEventListener('submit', function (e) {
            if (!campoId.value) {
                e.preventDefault();
                marcar('Escolha um cliente da lista antes de salvar.', false);
                busca.focus();
            }
        });
    }

    // Aviso de fim de semana
    var data = document.getElementById('data');
    var aviso = document.getElementById('aviso-fds');
    function checarData() {
        if (!data || !data.value) { aviso.hidden = true; return; }
        var d = new Date(data.value + 'T12:00:00');
        aviso.hidden = [0, 6].indexOf(d.getDay()) === -1;
    }
    if (data) { data.addEventListener('change', checarData); checarData(); }
})();
