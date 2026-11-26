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
    const tabla = document.getElementById('tablaMateriales');
    if (!tabla) return;

    tabla.addEventListener('click', function (e) {
        const btn = e.target.closest('.btnEditar');
        if (!btn) return;

        e.preventDefault();

        document.getElementById('edit_id').value = btn.dataset.id;
        document.getElementById('edit_nombre').value = btn.dataset.nombre;
        document.getElementById('edit_cantidad').value = btn.dataset.cantidad;
        document.getElementById('edit_fecha').value = btn.dataset.fecha;

        const modal = new bootstrap.Modal(document.getElementById('modalEditar'));
        modal.show();
    });
}

function inicializarBuscador() {
    const buscador = document.getElementById('buscadorMaterial');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/buscar-materiales/?q=${this.value}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="4" style="text-align: center; color: #64748b; padding: 20px;">
                                No se encontraron materiales que coincidan con la búsqueda.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(material => {
                    filas += `
                        <tr>
                            <td><strong>${material.nom_material}</strong></td>
                            <td>${material.cant_material}</td>
                            <td>${material.fechaing_texto}</td>
                            <td class="celda-acciones">
                                <a href="#" class="enlace-accion editar btnEditar"
                                    data-id="${material.id}"
                                    data-nombre="${material.nom_material}"
                                    data-cantidad="${material.cant_material}"
                                    data-fecha="${material.fechaing_iso}"
                                    title="Editar">
                                    <i class="fa-solid fa-pen-to-square"></i>
                                </a>
                                <a href="#"
                                    class="enlace-accion eliminar"
                                    title="Eliminar"
                                    onclick="confirmarEliminar(${material.id})">
                                    <i class="fa-solid fa-trash"></i>
                                </a>
                            </td>
                        </tr>
                    `;
                });

                document.getElementById('tablaMateriales').innerHTML = filas;
            })
            .catch(err => console.error('Error al buscar materiales:', err));
    });
}

function confirmarEliminar(id) {
    Swal.fire({
        title: "¿Eliminar material?",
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

document.addEventListener('DOMContentLoaded', function () {
    inicializarBotonesEditar();
    inicializarBuscador();
    mostrarMensajesDjango();
});