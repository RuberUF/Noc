// administrador-configuraciones.js

document.addEventListener('DOMContentLoaded', function () {
    const botonesTema = document.querySelectorAll('.btn-tema');
    
    // 1. Leer el tema guardado en LocalStorage (por defecto claro)
    const temaGuardado = localStorage.getItem('tema-sistema') || 'claro';
    
    // CORRECCIÓN: Aplicar el tema inmediatamente al cargar esta página específica
    aplicarTemaGlobal(temaGuardado);
    marcarBotónActivo(temaGuardado);

    botonesTema.forEach(btn => {
        btn.addEventListener('click', function () {
            const temaSeleccionado = this.dataset.tema;
            
            // Guardar la preferencia
            localStorage.setItem('tema-sistema', temaSeleccionado);
            
            // Aplicar el cambio de clases al body global
            aplicarTemaGlobal(temaSeleccionado);
            marcarBotónActivo(temaSeleccionado);
            
            // Alerta estética rápida de confirmación
            Swal.fire({
                title: 'Apariencia Actualizada',
                text: `Cambiado a modo ${temaSeleccionado}`,
                icon: 'success',
                timer: 1000,
                showConfirmButton: false
            });
        });
    });

    function marcarBotónActivo(tema) {
        botonesTema.forEach(btn => {
            if (btn.dataset.tema === tema) {
                btn.classList.add('btn-dark', 'text-white');
                btn.classList.remove('btn-outline-dark');
            } else {
                btn.classList.remove('btn-dark', 'text-white');
                btn.classList.add('btn-outline-dark');
            }
        });
    }
});

// Esta función aplica las clases tanto al body como al html para asegurar cobertura global
function aplicarTemaGlobal(tema) {
    // Removemos las clases de ambos elementos por si acaso
    document.body.classList.remove('modo-oscuro', 'modo-aesthetic');
    document.documentElement.classList.remove('modo-oscuro', 'modo-aesthetic');
    
    if (tema === 'oscuro') {
        document.body.classList.add('modo-oscuro');
        document.documentElement.classList.add('modo-oscuro');
    } else if (tema === 'aesthetic') {
        document.body.classList.add('modo-aesthetic');
        document.documentElement.classList.add('modo-aesthetic');
    }
}