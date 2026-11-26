
// administrador-turnos.js
// Lógica de la vista de Gestión de Turnos - Sporting Club Huaraz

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

// 1. Delegación de eventos para edición
function inicializarBotonesEditar() {
    const tabla = document.getElementById('tablaTurno');
    if (!tabla) return;

    tabla.addEventListener('click', function (e) {
        const btn = e.target.closest('.btnEditar');
        if (!btn) return;

        e.preventDefault();

        document.getElementById('edit_id').value = btn.dataset.id;
        document.getElementById('edit_turno').value = btn.dataset.turno;
        document.getElementById('edit_horario_inic').value = btn.dataset.horaInicio;
        document.getElementById('edit_horario_fin').value = btn.dataset.horaFin;
        document.getElementById('edit_deporte').value = btn.dataset.deporte;
        document.getElementById('edit_periodo').value = btn.dataset.periodo;

        const diasGuardados = (btn.dataset.dias || '')
            .split(',')
            .map(dia => dia.trim());

        document.querySelectorAll('#modalEditar .edit-dia').forEach(checkbox => {
            checkbox.checked = diasGuardados.includes(checkbox.value);
        });

        const modalElemento = document.getElementById('modalEditar');
        const modal = bootstrap.Modal.getOrCreateInstance(modalElemento);
        modal.show();
    });
}

// 2. Buscador asíncrono
function inicializarBuscador() {
    const buscador = document.getElementById('buscadorTurno');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/buscar-turno/?q=${encodeURIComponent(this.value)}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="7" style="text-align: center; color: #64748b; padding: 20px;">
                                No se encontraron turnos que coincidan con la búsqueda.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(turno => {
                    filas += `
                        <tr>
                            <td>${turno.nom_turno}</td>
                            <td>${turno.dias_turno}</td>
                            <td>${turno.horario_texto}</td>
                            <td>${turno.deporte_texto}</td>
                            <td>${turno.periodo_texto}</td>
                            <td>${turno.categoria_texto || 'Sin categoría'}</td>
                            <td class="celda-acciones">
                                <a href="#" class="enlace-accion editar btnEditar"
                                    data-id="${turno.id}"
                                    data-turno="${turno.nom_turno}"
                                    data-dias="${turno.dias_turno}"
                                    data-hora-inicio="${turno.horario_inic}"
                                    data-hora-fin="${turno.horario_fin}"
                                    data-deporte="${turno.deporte_id}"
                                    data-periodo="${turno.periodo_id}"
                                    title="Editar">
                                    <i class="fa-solid fa-pen-to-square"></i>
                                </a>
                                <a href="#"
                                    class="enlace-accion eliminar"
                                    title="Eliminar"
                                    onclick="confirmarEliminar(${turno.id})">
                                    <i class="fa-solid fa-trash"></i>
                                </a>
                            </td>
                        </tr>
                    `;
                });

                document.getElementById('tablaTurno').innerHTML = filas;
            })
            .catch(err => console.error('Error al buscar turnos:', err));
    });
}

// 3. Confirmación de borrado físico
function confirmarEliminar(id) {
    Swal.fire({
        title: "¿Eliminar turno?",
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

// 4. Notificaciones flash desde Backend
function mostrarMensajesDjango() {
    const contenedor = document.getElementById('django-messages');
    if (!contenedor) return;

    let mensajes = [];
    try {
        mensajes = JSON.parse(contenedor.textContent);
    } catch (e) {
        console.error('Error al deserializar mensajes:', e);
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

document.addEventListener('DOMContentLoaded', function () {
    inicializarBotonesEditar();
    inicializarBuscador();
    mostrarMensajesDjango();
});
