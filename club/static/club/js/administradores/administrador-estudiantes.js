// administrador-estudiantes.js
// Lógica de la vista de Gestión de Estudiantes - Sporting Club Huaraz

// ---------------------------------------------------------
// Utilidad: obtener el valor de una cookie por nombre
// (necesario para el token CSRF, ya que este archivo .js
// no es procesado por el motor de templates de Django)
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
// 1. Botones "Editar": llenan el modal de edición
//
// IMPORTANTE: usamos DELEGACIÓN DE EVENTOS (un solo listener
// puesto en la tabla, no uno por cada botón). El buscador
// reemplaza el innerHTML de #tablaEstudiantes con filas nuevas;
// si pegáramos un listener por botón al cargar la página, esas
// filas nuevas nunca tendrían el evento y "Editar" no respondería.
// Con delegación, un solo listener cubre filas presentes y futuras.
// ---------------------------------------------------------
function inicializarBotonesEditar() {
    const tabla = document.getElementById('tablaEstudiantes');
    if (!tabla) return;

    tabla.addEventListener('click', function (e) {
        const btn = e.target.closest('.btnEditar');
        if (!btn) return;

        e.preventDefault();

        document.getElementById('edit_id').value = btn.dataset.id;
        document.getElementById('edit_dni').value = btn.dataset.dni;
        document.getElementById('edit_apellidop').value = btn.dataset.apellidop;
        document.getElementById('edit_apellidom').value = btn.dataset.apellidom;
        document.getElementById('edit_nombres').value = btn.dataset.nombres;
        document.getElementById('edit_fecha').value = btn.dataset.fecha;
        document.getElementById('edit_genero').value = btn.dataset.genero;
        document.getElementById('edit_nombreAp').value = btn.dataset.nombresap;
        document.getElementById('edit_apellidoAp').value = btn.dataset.apellidosap;
        document.getElementById('edit_telefono').value = btn.dataset.telefono;
        document.getElementById('edit_direccion').value = btn.dataset.direccion;

        const modal = new bootstrap.Modal(document.getElementById('modalEditar'));
        modal.show();
    });
}

// ---------------------------------------------------------
// 2. Buscador de estudiantes (AJAX)
//
// Las filas generadas aquí deben tener EXACTAMENTE la misma
// estructura (10 columnas) y los mismos data-* / onclick que
// las filas que renderiza Django, para que editar/eliminar
// funcionen igual en ambos casos.
// ---------------------------------------------------------
function inicializarBuscador() {
    const buscador = document.getElementById('buscadorEstudiante');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/buscar-estudiantes/?q=${this.value}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="10" style="text-align: center; color: #64748b; padding: 20px;">
                                No se encontraron estudiantes que coincidan con la búsqueda.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(estudiante => {
                    filas += `
                        <tr>
                            <td>${estudiante.dni}</td>
                            <td>${estudiante.nombre}</td>
                            <td>${estudiante.fecha}</td>
                            <td>${estudiante.genero}</td>
                            <td>${estudiante.apoderado}</td>
                            <td>${estudiante.telefono}</td>
                            <td>${estudiante.direccion}</td>
                            <td><span class="etiqueta-categoria">${estudiante.categoria}</span></td>
                            <td><span style="color: #2ecc71; font-weight: 600;"> ${estudiante.estado_pago} </span></td>
                            <td class="celda-acciones">
                                <a href="#" class="enlace-accion editar btnEditar"
                                    data-id="${estudiante.id}"
                                    data-dni="${estudiante.dni}"
                                    data-apellidop="${estudiante.apellido_paterno}"
                                    data-apellidom="${estudiante.apellido_materno}"
                                    data-nombres="${estudiante.nombres}"
                                    data-fecha="${estudiante.fecha_iso}"
                                    data-genero="${estudiante.genero}"
                                    data-nombresap="${estudiante.nombres_apoderado}"
                                    data-apellidosap="${estudiante.apellidos_apoderado}"
                                    data-telefono="${estudiante.telefono}"
                                    data-direccion="${estudiante.direccion}"
                                    title="Editar">
                                    <i class="fa-solid fa-pen-to-square"></i>
                                </a>
                                <a href="#"
                                    class="enlace-accion eliminar"
                                    title="Eliminar"
                                    onclick="confirmarEliminar(${estudiante.id})">
                                    <i class="fa-solid fa-trash"></i>
                                </a>
                            </td>
                        </tr>
                    `;
                });

                document.getElementById('tablaEstudiantes').innerHTML = filas;
            })
            .catch(err => console.error('Error al buscar estudiantes:', err));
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
        title: "¿Eliminar estudiante?",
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
//    Vienen del HTML en <script type="application/json" id="django-messages">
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
    if (e.target.classList.contains('solo-numeros')) {
        // Quita todo lo que no sea número
        e.target.value = e.target.value.replace(/[^0-9]/g, '');

        // Recorta según el maxlength del input (8 para DNI, 9 para teléfono)
        const max = parseInt(e.target.getAttribute('maxlength'));
        if (max && e.target.value.length > max) {
            e.target.value = e.target.value.slice(0, max);
        }
    }
    if (e.target.classList.contains('solo-letras')) {
        e.target.value = e.target.value.replace(/[^a-zA-ZáéíóúÁÉÍÓÚñÑ\s]/g, '');
    }
});
// ---------------------------------------------------------
// Inicialización al cargar el DOM
// ---------------------------------------------------------
document.addEventListener('DOMContentLoaded', function () {
    inicializarBotonesEditar();
    inicializarBuscador();
    inicializarAutocompletadoDni();
    mostrarMensajesDjango();
});