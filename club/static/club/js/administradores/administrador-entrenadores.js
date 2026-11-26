// administrador-entrenadores.js
// Lógica de la vista de Gestión de Entrenadores - Sporting Club Huaraz

// ---------------------------------------------------------
// Utilidad: obtener el valor de una cookie por nombre
// (necesario para el token CSRF en peticiones POST hechas
// desde JS, ya que este archivo no es procesado por Django)
// ---------------------------------------------------------
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

const csrftoken = getCookie('csrftoken');

// ---------------------------------------------------------
// Carga directamente los datos de la tarjeta y abre el formulario de edición.
function cargarEntrenadorEditar(btn) {
    document.getElementById('edit_id').value = btn.dataset.id || '';
    document.getElementById('edit_dni').value = btn.dataset.dni || '';
    document.getElementById('edit_apellidop').value = btn.dataset.apellidop || '';
    document.getElementById('edit_apellidom').value = btn.dataset.apellidom || '';
    document.getElementById('edit_nombres').value = btn.dataset.nombres || '';
    document.getElementById('edit_fecha').value = btn.dataset.fecha || '';
    document.getElementById('edit_genero').value = btn.dataset.genero || '';
    document.getElementById('edit_telefono').value = btn.dataset.telefono || '';
    document.getElementById('edit_deporte').value = btn.dataset.deporte || '';
    const sueldo = (btn.getAttribute('data-sueldo') || '').trim().replace(',', '.');
    document.getElementById('edit_sueldo').value = sueldo;

    const fotoActual = document.getElementById('fotoActualEntrenador');
    const vistaPrevia = document.getElementById('vistaPreviaFotoEntrenador');
    const foto = (btn.dataset.url || '').trim();
    if (fotoActual && vistaPrevia) {
        vistaPrevia.src = foto ? (/^https?:\/\//i.test(foto) ? foto : `/media/${foto.replace(/^\/+/, '')}`) : '';
        fotoActual.hidden = !foto;
    }
    bootstrap.Modal.getOrCreateInstance(document.getElementById('modalEditar')).show();
}
window.cargarEntrenadorEditar = cargarEntrenadorEditar;

// ---------------------------------------------------------
// 2. Filtro local de tarjetas completas.
// ---------------------------------------------------------
function inicializarBuscador() {
    const buscador = document.getElementById('buscadorEntrenador');
    if (!buscador) return;

    buscador.addEventListener('input', function () {
        const query = this.value.trim().toLocaleLowerCase();
        const contenedor = document.getElementById('tablaEntrenadores');
        const tarjetas = contenedor ? contenedor.querySelectorAll(':scope > .tarjeta-entrenador') : [];
        tarjetas.forEach(card => {
            const texto = (card.dataset.busqueda || card.textContent).toLocaleLowerCase();
            const coincide = texto.includes(query);
            card.style.display = coincide ? 'flex' : 'none';
        });
        const vacio = document.getElementById('sinResultadosEntrenadores');
        if (vacio) vacio.hidden = Array.from(tarjetas).some(card => card.style.display !== 'none');
    });
}

// ---------------------------------------------------------
// 3. Autocompletado de datos de la persona según el DNI
// ---------------------------------------------------------
function inicializarAutocompletadoDni() {
    const campoDni = document.getElementById('dni');
    if (!campoDni) return;

    campoDni.addEventListener('input', function () {
        const dni = this.value.trim();

        if (dni.length !== 8) {
            limpiarCamposPersona();
            return;
        }

        fetch(`/buscar-persona/?dni=${dni}`)
            .then(res => res.json())
            .then(data => {
                if (data.encontrado) {
                    document.getElementById('apellido_paterno').value = data.apellido_paterno;
                    document.getElementById('apellido_materno').value = data.apellido_materno;
                    document.getElementById('nombres').value = data.nombres;
                    document.getElementById('fecha_nacimiento').value = data.fecha_nacimiento;
                    document.getElementById('genero').value = data.genero;
                } else {
                    limpiarCamposPersona();
                }
            });
    });
}

function limpiarCamposPersona() {
    document.getElementById('apellido_paterno').value = '';
    document.getElementById('apellido_materno').value = '';
    document.getElementById('nombres').value = '';
    document.getElementById('fecha_nacimiento').value = '';
    document.getElementById('genero').value = '';
}

// ---------------------------------------------------------
// 4. Confirmación y envío del formulario de eliminación
// ---------------------------------------------------------
function confirmarEliminar(id) {
    Swal.fire({
        title: "¿Eliminar entrenador?",
        text: "Esta acción no se puede deshacer",
        icon: "warning",
        showCancelButton: true,
        confirmButtonText: "Sí, eliminar",
        cancelButtonText: "Cancelar"
    }).then((result) => {
        if (result.isConfirmed) {
            const form = document.createElement("form");
            form.method = "POST";
            form.action = "";

            const inputCsrf = document.createElement("input");
            inputCsrf.type = "hidden";
            inputCsrf.name = "csrfmiddlewaretoken";
            inputCsrf.value = csrftoken;

            const inputAccion = document.createElement("input");
            inputAccion.type = "hidden";
            inputAccion.name = "accion";
            inputAccion.value = "eliminar";

            const inputId = document.createElement("input");
            inputId.type = "hidden";
            inputId.name = "id";
            inputId.value = id;

            form.appendChild(inputCsrf);
            form.appendChild(inputAccion);
            form.appendChild(inputId);

            document.body.appendChild(form);
            form.submit();
        }
    });
}

// ---------------------------------------------------------
// 5. Mensajes de Django (success/error) mostrados con SweetAlert2
// ---------------------------------------------------------
function mostrarMensajesDjango() {
    const contenedor = document.getElementById('django-messages');
    if (!contenedor) return;

    let mensajes = [];
    try {
        mensajes = JSON.parse(contenedor.textContent);
    } catch (e) {
        console.error('Error al leer los mensajes de Django:', e);
        return;
    }

    mensajes.forEach(mensaje => {
        Swal.fire({
            title: mensaje.tags === 'success' ? 'Éxito' : 'Error',
            text: mensaje.texto,
            icon: mensaje.tags === 'success' ? 'success' : 'error',
            confirmButtonText: 'Aceptar'
        });
    });
}

document.addEventListener('input', function (e) {
    // 1. FILTRO SOLO NÚMEROS ENTEROS (DNI, Teléfono)
    if (e.target.classList.contains('solo-numeros')) {
        e.target.value = e.target.value.replace(/[^0-9]/g, '');

        const max = parseInt(e.target.getAttribute('maxlength'));
        if (max && e.target.value.length > max) {
            e.target.value = e.target.value.slice(0, max);
        }
    }

    // 2. FILTRO SOLO DECIMALES (Para Sueldo Base)
    if (e.target.classList.contains('solo-decimales')) {
        // Permite números y un solo punto o coma decimal
        let valor = e.target.value.replace(/[^0-9.,]/g, '');
        
        // Si hay más de un punto/coma, mantiene solo el primero
        const partes = valor.split(/[.,]/);
        if (partes.length > 2) {
            valor = partes[0] + '.' + partes.slice(1).join('');
        } else if (partes.length === 2) {
            valor = partes[0] + '.' + partes[1];
        }
        
        e.target.value = valor;
    }

    // 3. FILTRO SOLO LETRAS Y ESPACIOS (Nombres y Apellidos)
    if (e.target.classList.contains('solo-letras')) {
        e.target.value = e.target.value.replace(/[^a-zA-ZáéíóúÁÉÍÓÚñÑ\s]/g, '');
    }
});

// ---------------------------------------------------------
// Inicialización al cargar el DOM
// ---------------------------------------------------------
document.addEventListener('DOMContentLoaded', function () {
    inicializarBuscador();
    inicializarAutocompletadoDni();
    mostrarMensajesDjango();
});
