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

function inicializarBotonesEditar() {
    const tabla = document.getElementById('tablaAsignaciones');
    if (!tabla) return;

    tabla.addEventListener('click', function (e) {
        const btn = e.target.closest('.btnEditar');
        if (!btn) return;

        e.preventDefault();

        document.getElementById('edit_id').value = btn.dataset.id;
        document.getElementById('edit_entrenador').value = btn.dataset.entrenador;
        document.getElementById('edit_turno').value = btn.dataset.turno;

        const modal = new bootstrap.Modal(document.getElementById('modalEditar'));
        modal.show();
    });
}

function inicializarBuscador() {
    const buscador = document.getElementById('buscadorAsignacion');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/buscar-entrenador-turno/?q=${this.value}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="6" style="text-align: center; color: #64748b; padding: 20px;">
                                No se encontraron asignaciones que coincidan con la búsqueda.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(asignacion => {
                    filas += `
                        <tr>
                            <td><strong>${asignacion.nombre_entrenador}</strong></td>
                            <td>${asignacion.nom_turno}</td>
                            <td>${asignacion.nom_deporte}</td>
                            <td>${asignacion.horario}</td>
                            <td>${asignacion.dias_turno}</td>
                            <td class="celda-acciones">
                                <a href="#" class="enlace-accion editar btnEditar"
                                    data-id="${asignacion.id}"
                                    data-entrenador="${asignacion.fk_entrenadores_id}"
                                    data-turno="${asignacion.fk_turnos_id}"
                                    title="Editar">
                                    <i class="fa-solid fa-pen-to-square"></i>
                                </a>
                                <a href="#"
                                    class="enlace-accion eliminar"
                                    title="Eliminar"
                                    onclick="confirmarEliminar(${asignacion.id})">
                                    <i class="fa-solid fa-trash"></i>
                                </a>
                            </td>
                        </tr>
                    `;
                });

                document.getElementById('tablaAsignaciones').innerHTML = filas;
            })
            .catch(err => console.error('Error al buscar asignaciones:', err));
    });
}

function confirmarEliminar(id) {
    Swal.fire({
        title: "¿Eliminar asignación?",
        text: "El entrenador dejará de estar asignado a ese turno",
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
    if (e.target.classList.contains('solo-numeros')) {
        // Quita todo lo que no sea número
        e.target.value = e.target.value.replace(/[^0-9]/g, '');

        // Recorta según el maxlength del input (8 para DNI, 9 para teléfono)
        const max = parseInt(e.target.getAttribute('maxlength'));
        if (max && e.target.value.length > max) {
            e.target.value = e.target.value.slice(0, max);
        }
    }
});

document.addEventListener('DOMContentLoaded', function () {
    inicializarBotonesEditar();
    inicializarBuscador();
    mostrarMensajesDjango();
});