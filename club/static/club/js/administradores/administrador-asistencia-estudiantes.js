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
const estadosDisponibles = JSON.parse(document.getElementById('estados-disponibles').textContent);

function construirSelectEstados(idUnico) {
    const presente = estadosDisponibles.find(e => /asist|presen/i.test(e.nombre));
    const falta = estadosDisponibles.find(e => /falt|ausen/i.test(e.nombre));
    if (!presente || !falta) return '<span class="text-danger">Configura estados Asistió y Faltó</span>';
    return `<button type="button" class="btn-estado-asistencia" data-presente="${presente.id}" data-falta="${falta.id}" data-estado="${presente.id}" aria-label="Cambiar asistencia">A</button>`;
}

function cargarListaEstudiantes() {
    const turnoId = document.getElementById('selectTurno').value;
    const cuerpoTabla = document.getElementById('cuerpoPaseLista');
    const tabla = document.getElementById('tablaPaseLista');
    const sinEstudiantes = document.getElementById('sinEstudiantes');
    const btnGuardar = document.getElementById('btnGuardarLista');

    if (!turnoId) {
        Swal.fire('Atención', 'Selecciona un turno primero', 'warning');
        return;
    }

    fetch(`/obtener-estudiantes-turno/?turno_id=${turnoId}`)
        .then(response => response.json())
        .then(data => {
            cuerpoTabla.innerHTML = '';

            if (data.length === 0) {
                tabla.style.display = 'none';
                btnGuardar.style.display = 'none';
                sinEstudiantes.style.display = 'block';
                return;
            }

            sinEstudiantes.style.display = 'none';
            tabla.style.display = 'table';
            btnGuardar.style.display = 'inline-block';

            data.forEach((estudiante, index) => {
                cuerpoTabla.innerHTML += `
                    <tr data-estudiante="${estudiante.fk_estudiantes}">
                        <td><strong>${estudiante.nombre_completo}</strong></td>
                        <td>${construirSelectEstados(index)}</td>
                        <td><input type="text" class="form-control input-observacion" placeholder="Observación opcional"></td>
                    </tr>
                `;
            });
        })
        .catch(err => console.error('Error al cargar estudiantes del turno:', err));
}

function guardarPaseLista() {
    const turnoId = document.getElementById('selectTurno').value;
    const fecha = document.getElementById('fechaAsistencia').value;

    if (!turnoId || !fecha) {
        Swal.fire('Atención', 'Selecciona fecha y turno antes de guardar', 'warning');
        return;
    }

    const filas = document.querySelectorAll('#cuerpoPaseLista tr');
    const entradas = [];

    filas.forEach(fila => {
        entradas.push({
            fk_estudiantes: fila.dataset.estudiante,
            fk_estado_asistencias: fila.querySelector('.btn-estado-asistencia').dataset.estado,
            observacion: fila.querySelector('.input-observacion').value,
        });
    });

    const form = document.createElement('form');
    form.method = 'POST';
    form.action = '';

    const campos = {
        csrfmiddlewaretoken: csrftoken,
        accion: 'registrar_lista',
        fecha_asistencia: fecha,
        fk_turnos: turnoId,
        entradas: JSON.stringify(entradas),
    };

    Object.entries(campos).forEach(([nombre, valor]) => {
        const input = document.createElement('input');
        input.type = 'hidden';
        input.name = nombre;
        input.value = valor;
        form.appendChild(input);
    });

    document.body.appendChild(form);
    form.submit();
}

document.addEventListener('click', event => {
    const button = event.target.closest('.btn-estado-asistencia');
    if (!button) return;
    const esPresente = button.dataset.estado === button.dataset.presente;
    button.dataset.estado = esPresente ? button.dataset.falta : button.dataset.presente;
    button.textContent = esPresente ? 'F' : 'A';
    button.style.cssText = esPresente ? 'background:#dc2626;color:white;border:0;border-radius:50%;width:42px;height:42px' : 'background:#16a34a;color:white;border:0;border-radius:50%;width:42px;height:42px';
});

function inicializarBotonesEditar() {
    const tabla = document.getElementById('tablaHistorial');
    if (!tabla) return;

    tabla.addEventListener('click', function (e) {
        const btn = e.target.closest('.btnEditar');
        if (!btn) return;

        e.preventDefault();

        document.getElementById('edit_id').value = btn.dataset.id;
        document.getElementById('edit_estado').value = btn.dataset.estado;
        document.getElementById('edit_rendimiento').value = btn.dataset.rendimiento;
        document.getElementById('edit_observacion').value = btn.dataset.observacion;

        const modal = new bootstrap.Modal(document.getElementById('modalEditar'));
        modal.show();
    });
}

function inicializarBuscador() {
    const buscador = document.getElementById('buscadorAsistencia');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/buscar-asistencia-estudiantes/?q=${this.value}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="7" style="text-align: center; color: #64748b; padding: 20px;">
                                No se encontraron asistencias que coincidan con la búsqueda.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(h => {
                    filas += `
                        <tr>
                            <td><strong>${h.nombre_estudiante}</strong></td>
                            <td>${h.nom_turno}</td>
                            <td>${h.fecha_texto}</td>
                            <td>${h.estado}</td>
                            <td>${h.rendimiento || '-'}</td>
                            <td>${h.observacion || '-'}</td>
                            <td class="celda-acciones">
                                <a href="#" class="enlace-accion editar btnEditar"
                                    data-id="${h.id}"
                                    data-estado="${h.fk_estado_asistencias_id}"
                                    data-rendimiento="${h.rendimiento}"
                                    data-observacion="${h.observacion}"
                                    title="Editar">
                                    <i class="fa-solid fa-pen-to-square"></i>
                                </a>
                                <a href="#"
                                    class="enlace-accion eliminar"
                                    title="Eliminar"
                                    onclick="confirmarEliminar(${h.id})">
                                    <i class="fa-solid fa-trash"></i>
                                </a>
                            </td>
                        </tr>
                    `;
                });

                document.getElementById('tablaHistorial').innerHTML = filas;
            })
            .catch(err => console.error('Error al buscar asistencias:', err));
    });
}

function confirmarEliminar(id) {
    Swal.fire({
        title: "¿Eliminar registro de asistencia?",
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
            title: mensaje.tags === 'success' ? 'Éxito' : (mensaje.tags === 'warning' ? 'Atención' : 'Error'),
            text: mensaje.texto,
            icon: mensaje.tags === 'success' ? 'success' : (mensaje.tags === 'warning' ? 'warning' : 'error'),
            confirmButtonText: 'Aceptar'
        });
    });
}

document.addEventListener('DOMContentLoaded', function () {
    document.getElementById('btnCargarLista').addEventListener('click', cargarListaEstudiantes);
    document.getElementById('btnGuardarLista').addEventListener('click', guardarPaseLista);
    inicializarBotonesEditar();
    inicializarBuscador();
    mostrarMensajesDjango();
});
