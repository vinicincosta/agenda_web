// Tela de consultas: busca rápida por nome do cliente e confirmação ao cancelar
(function () {
    var busca = document.getElementById('busca-cliente');
    var contagem = document.getElementById('contagem');

    if (busca) {
        busca.addEventListener('input', function () {
            var termo = busca.value.trim().toLowerCase();
            var cards = document.querySelectorAll('.card-consulta');
            var visiveis = 0;

            cards.forEach(function (card) {
                var bate = card.dataset.cliente.indexOf(termo) !== -1;
                card.hidden = !bate;
                if (bate) { visiveis++; }
            });

            // Esconde o título do dia quando nenhuma consulta dele aparece
            document.querySelectorAll('.dia').forEach(function (dia) {
                dia.hidden = !dia.querySelector('.card-consulta:not([hidden])');
            });

            if (contagem) {
                contagem.textContent = visiveis + (visiveis === 1 ? ' consulta' : ' consultas') +
                    (termo ? ' (filtrando por "' + busca.value.trim() + '")' : '');
            }
        });
    }

    // Confirmação antes de cancelar (o texto vem em data-confirma, sem montar JavaScript com dados do cliente)
    document.querySelectorAll('form[data-confirma]').forEach(function (form) {
        form.addEventListener('submit', function (e) {
            if (!confirm(form.dataset.confirma)) { e.preventDefault(); }
        });
    });
})();
