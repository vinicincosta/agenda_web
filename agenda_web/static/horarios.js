// Formulário de consulta: mostra a grade de horários livres do médico no dia escolhido.
// Clicar num horário livre preenche o campo "Horário" (o select continua valendo, caso o JavaScript falhe).
(function () {
    var grade = document.getElementById('grade-horarios');
    if (!grade) { return; }

    var info = document.getElementById('grade-info');
    var medico = document.getElementById('medico');       // não existe quando quem está logado é o médico
    var data = document.getElementById('data');
    var hora = document.getElementById('hora');
    var duracao = document.getElementById('duracao');
    var contador = 0;

    function medicoId() {
        if (medico) { return medico.value; }
        return grade.dataset.medico || 'proprio';
    }

    function marcarSelecionado() {
        grade.querySelectorAll('.slot').forEach(function (b) {
            b.classList.toggle('escolhido', b.dataset.hora === hora.value);
        });
    }

    function carregar() {
        var m = medicoId();
        if (!data.value || (medico && !m)) {
            grade.innerHTML = '';
            info.textContent = 'Escolha médico e data para ver os horários livres.';
            return;
        }

        var minha = ++contador;  // descarta respostas antigas que cheguem atrasadas
        var params = new URLSearchParams({ data: data.value, duracao: duracao.value });
        if (medico) { params.set('medico_id', m); }
        if (grade.dataset.ignorar) { params.set('ignorar_consulta', grade.dataset.ignorar); }

        fetch(grade.dataset.url + '?' + params.toString(), { credentials: 'same-origin' })
            .then(function (r) {
                if (r.status === 401) { window.location = '/login'; return null; }
                return r.json();
            })
            .then(function (dados) {
                if (!dados || minha !== contador) { return; }
                grade.innerHTML = '';
                if (dados.erro) { info.textContent = dados.erro; return; }

                if (dados.horarios.length === 0) {
                    info.textContent = 'A clínica não atende nesse dia (fim de semana).';
                    return;
                }

                var livres = 0;
                dados.horarios.forEach(function (h) {
                    var b = document.createElement('button');   // textContent: nada vira HTML
                    b.type = 'button';
                    b.className = 'slot ' + (h.livre ? 'livre' : 'ocupado');
                    b.dataset.hora = h.hora;
                    b.textContent = h.hora;
                    if (h.livre) { livres++; } else { b.disabled = true; b.title = h.motivo; }
                    grade.appendChild(b);
                });
                info.textContent = livres + ' horário' + (livres === 1 ? '' : 's') + ' livre' + (livres === 1 ? '' : 's') +
                    ' (duração de ' + dados.duracao + ' min). Passe o mouse nos cinzas para ver o motivo.';
                marcarSelecionado();
            })
            .catch(function () { info.textContent = 'Não foi possível carregar os horários agora.'; });
    }

    grade.addEventListener('click', function (e) {
        var b = e.target.closest('.slot.livre');
        if (!b) { return; }
        hora.value = b.dataset.hora;
        marcarSelecionado();
    });
    hora.addEventListener('change', marcarSelecionado);

    [medico, data, duracao].forEach(function (el) { if (el) { el.addEventListener('change', carregar); } });
    carregar();
})();
