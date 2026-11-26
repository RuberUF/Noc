// administrador-pagos-entrenadores.js
// Lógica de la vista de Gestión de Pagos de Entrenadores - Sporting Club Huaraz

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
// 1. Delegación de Eventos para botones de Edición (Modal)
// ---------------------------------------------------------
function inicializarBotonesEditar() {
    const tabla = document.getElementById('tablaPagosEntrenadores');
    if (!tabla) return;

    tabla.addEventListener('click', function (e) {
        const btn = e.target.closest('.btnEditar');
        if (!btn) return;

        e.preventDefault();

        // Trasladar datos recuperados de los data-* atributos al modal de edición
        document.getElementById('edit_id').value = btn.dataset.id;
        document.getElementById('edit_entrenador').value = btn.dataset.entrenador;
        document.getElementById('edit_monto').value = btn.dataset.monto;
        document.getElementById('edit_boleta').value = btn.dataset.boleta;
        document.getElementById('edit_tipo').value = btn.dataset.tipo;

        bootstrap.Modal.getOrCreateInstance(document.getElementById('modalEditar')).show();
    });
}

// ---------------------------------------------------------
// 2. Buscador asíncrono en tiempo real (AJAX)
// ---------------------------------------------------------
function inicializarBuscador() {
    const buscador = document.getElementById('buscadorPagoEntrenador');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/buscar-pagos-entrenadores/?q=${this.value}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="9" style="text-align: center; color: #64748b; padding: 20px;">
                                No se encontraron registros de egresos que coincidan con los criterios.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(pago => {
                    filas += `
                        <tr>
                            <td><strong>${pago.entrenador}</strong></td>
                            <td>${pago.deporte}</td>
                            <td>S/. ${pago.sueldo_base}</td> 
                            <td><span class="badge bg-primary">${pago.codigo_pago || '—'}</span></td>
                            <td><span class="badge bg-dark">${pago.nro_boletaE}</span></td>
                            <td style="color: #22c55e; font-weight: bold;">S/. ${pago.monto}</td>
                            <td>${pago.tipo_pago}</td>
                            <td>${pago.fecha}</td>
                            <td class="celda-acciones">
                                <a href="#" class="enlace-accion editar btnEditar"
                                    data-id="${pago.id}"
                                    data-entrenador="${pago.id_entrenador}"
                                    data-monto="${pago.monto}"
                                    data-boleta="${pago.nro_boletaE}"
                                    data-tipo="${pago.id_tipo_pago}"
                                    title="Editar">
                                    <i class="fa-solid fa-pen-to-square"></i>
                                </a>
                                <a href="#"
                                    class="enlace-accion eliminar"
                                    title="Eliminar"
                                    onclick="confirmarEliminar(${pago.id})">
                                    <i class="fa-solid fa-trash"></i>
                                </a>
                            </td>
                        </tr>
                    `;
                });

                document.getElementById('tablaPagosEntrenadores').innerHTML = filas;
            })
            .catch(err => console.error('Error al realizar fetch en pagos de entrenadores:', err));
    });
}

// ---------------------------------------------------------
// 3. Confirmación de Eliminación con SweetAlert2
// ---------------------------------------------------------
function confirmarEliminar(id) {
    Swal.fire({
        title: "¿Anular este comprobante de pago?",
        text: "Se eliminará el registro contable seleccionado de la base de datos.",
        icon: "warning",
        showCancelButton: true,
        confirmButtonText: "Sí, eliminar egreso",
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


function inicializarSueldoAutomatico() {
    const entrenador = document.getElementById('fk_entrenador');
    const monto = document.getElementById('monto_pago');

    const entrenadorEditar = document.getElementById('edit_entrenador');
    const montoEditar = document.getElementById('edit_monto');

    function actualizarSueldo(select, campoMonto) {
        if (!select || !campoMonto) return;

        const opcion = select.options[select.selectedIndex];
        campoMonto.value = (opcion?.getAttribute('data-sueldo') || '').trim().replace(',', '.');
    }

    entrenador?.addEventListener('change', () => {
        actualizarSueldo(entrenador, monto);
    });
    document.getElementById('modalPagoEntrenador')?.addEventListener('shown.bs.modal', () => {
        actualizarSueldo(entrenador, monto);
    });

    entrenadorEditar?.addEventListener('change', () => {
        actualizarSueldo(entrenadorEditar, montoEditar);
    });
    document.getElementById('modalEditar')?.addEventListener('shown.bs.modal', () => {
        actualizarSueldo(entrenadorEditar, montoEditar);
    });
}

// ---------------------------------------------------------
// 4. Lector de mensajes flash de Django (SweetAlert2)
// ---------------------------------------------------------
function mostrarMensajesDjango() {
    const contenedor = document.getElementById('django-messages');
    if (!contenedor) return;

    let mensajes = [];
    try {
        mensajes = JSON.parse(contenedor.textContent);
    } catch (e) {
        console.error('Error de parseo JSON en mensajes flash:', e);
        return;
    }

    mensajes.forEach(mensaje => {
        Swal.fire({
            title: mensaje.tags === 'success' ? 'Éxito' : 'Error Técnico',
            text: mensaje.texto,
            icon: mensaje.tags === 'success' ? 'success' : 'error',
            confirmButtonText: 'Entendido'
        });
    });
}

// Inicialización general tras carga de componentes DOM

document.addEventListener('DOMContentLoaded', function () {
    inicializarBotonesEditar();
    inicializarBuscador();
    mostrarMensajesDjango();
    inicializarSueldoAutomatico();
});
