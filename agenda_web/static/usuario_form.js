// Formulário de usuário: o campo "médico" só aparece quando o papel é médico
(function () {
    var papel = document.getElementById('papel');
    var campo = document.getElementById('campo-medico');
    var medico = document.getElementById('medico');
    if (!papel) { return; }

    function atualizar() {
        var ehMedico = papel.value === 'medico';
        campo.hidden = !ehMedico;
        medico.required = ehMedico;
        if (!ehMedico) { medico.value = ''; }
    }
    papel.addEventListener('change', atualizar);
    atualizar();
})();
