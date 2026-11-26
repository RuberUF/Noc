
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

// 1. Botones de edición
function inicializarBotonesEditar() {
    const tabla = document.getElementById('tablaPeriodos');
    if (!tabla) return;

    tabla.addEventListener('click', function (e) {
        const btn = e.target.closest('.btnEditar');
        if (!btn) return;
        console.log("HTML DEL BOTÓN:", btn.outerHTML);
        console.log("Costo matrícula:", btn.getAttribute('data-costo-matricula'));
        console.log("Costo mensualidad:", btn.getAttribute('data-costo-mensualidad'));
        e.preventDefault();

        document.getElementById('edit_id').value = btn.getAttribute('data-id');
        document.getElementById('edit_nombre').value = btn.getAttribute('data-nombre');
        document.getElementById('edit_inicio').value = btn.getAttribute('data-inicio');
        document.getElementById('edit_fin').value = btn.getAttribute('data-fin');

        document.getElementById('edit_costo_matricula').value =
            btn.getAttribute('data-costo-matricula') || '0.00';

        document.getElementById('edit_costo_mensualidad').value =
            btn.getAttribute('data-costo-mensualidad') || '0.00';

        const modal = bootstrap.Modal.getOrCreateInstance(
            document.getElementById('modalEditar')
        );

        modal.show();
    });
}

// 2. Buscador
function inicializarBuscador() {
    const buscador = document.getElementById('buscadorPeriodo');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/buscar-periodos/?q=${encodeURIComponent(this.value)}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="7" style="text-align: center; color: #64748b; padding: 20px;">
                                No se encontraron periodos que coincidan con la búsqueda.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(periodo => {
                    filas += `
                        <tr>
                            <td><strong>${periodo.nom_periodo}</strong></td>
                            <td>${periodo.fecha_inicio_texto}</td>
                            <td>${periodo.fecha_fin_texto}</td>
                            <td>${periodo.turnos_texto}</td>
                            <td>S/ ${Number(periodo.costo_matricula).toFixed(2)}</td>
                            <td>S/ ${Number(periodo.costo_mensualidad).toFixed(2)}</td>
                            <td class="celda-acciones">
                                <a href="#" class="enlace-accion editar btnEditar"
                                    data-id="${periodo.id}"
                                    data-nombre="${periodo.nom_periodo}"
                                    data-inicio="${periodo.fecha_inicio_iso}"
                                    data-fin="${periodo.fecha_fin_iso}"
                                    data-costo-matricula="${periodo.costo_matricula}"
                                    data-costo-mensualidad="${periodo.costo_mensualidad}"
                                    title="Editar">
                                    <i class="fa-solid fa-pen-to-square"></i>
                                </a>
                                <a href="#"
                                    class="enlace-accion eliminar"
                                    title="Eliminar"
                                    onclick="confirmarEliminar(${periodo.id})">
                                    <i class="fa-solid fa-trash"></i>
                                </a>
                            </td>
                        </tr>
                    `;
                });

                document.getElementById('tablaPeriodos').innerHTML = filas;
            })
            .catch(err => console.error('Error al buscar periodos:', err));
    });
}

// 3. Eliminar periodo
function confirmarEliminar(id) {
    Swal.fire({
        title: "¿Eliminar periodo?",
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

// 4. Validaciones
function inicializarValidacionPeriodos() {
    const formularios = document.querySelectorAll(
        '#modalPeriodo form, #modalEditar form'
    );

    formularios.forEach(formulario => {
        formulario.addEventListener('submit', function (e) {
            const fechaInicio = formulario.querySelector('[name="fecha_inicio"]');
            const fechaFin = formulario.querySelector('[name="fecha_fin"]');
            const matricula = formulario.querySelector('[name="costo_matricula"]');
            const mensualidad = formulario.querySelector('[name="costo_mensualidad"]');

            if (fechaInicio.value && fechaFin.value &&
                fechaFin.value < fechaInicio.value) {
                e.preventDefault();
                Swal.fire({
                    title: 'Fechas incorrectas',
                    text: 'La fecha de fin no puede ser anterior a la fecha de inicio.',
                    icon: 'warning',
                    confirmButtonText: 'Aceptar'
                });
                return;
            }

            if (
                Number(matricula.value) < 0 ||
                Number(mensualidad.value) < 0
            ) {
                e.preventDefault();
                Swal.fire({
                    title: 'Costos incorrectos',
                    text: 'Los costos no pueden ser negativos.',
                    icon: 'warning',
                    confirmButtonText: 'Aceptar'
                });
            }
        });
    });
}

// 5. Mensajes Django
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
    inicializarValidacionPeriodos();
});
