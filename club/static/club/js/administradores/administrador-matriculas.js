// administrador-matriculas.js
// Lógica de Gestión de Matrículas - Sporting Club Huaraz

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
// 1. Buscador Selectivo de Estudiantes en el Modal
// ---------------------------------------------------------
function inicializarBusquedaEstudianteModal() {
    const comboTipo = document.getElementById('comboTipoBusqueda');
    const inputBuscar = document.getElementById('inputBuscarEstudianteModal');
    const btnBuscar = document.getElementById('btnBuscarEstudianteModal');
    const listaResultados = document.getElementById('resultadosBusquedaModal');
    const estudianteIdHidden = document.getElementById('estudiante_id');
    const estudianteNombreInput = document.getElementById('estudianteNombre');
    const btnAsignar = document.getElementById('btnAsignar');

    if (!inputBuscar || !listaResultados || !btnBuscar || !comboTipo) return;

    inputBuscar.disabled = false;
    inputBuscar.readOnly = false;

    comboTipo.addEventListener('change', function() {
        if (this.value === 'dni') {
            inputBuscar.placeholder = 'Ingrese 8 dígitos del DNI';
        } else {
            inputBuscar.placeholder = 'Ingrese nombre o apellido...';
        }
        inputBuscar.value = '';
        listaResultados.innerHTML = '';
        listaResultados.style.display = 'none';
        inputBuscar.focus();
    });

    function ejecutarBusqueda() {
        const query = inputBuscar.value.trim();
        const tipo = comboTipo.value;

        if (query.length < 2) {
            listaResultados.innerHTML = `<li class="list-group-item text-danger" style="font-size: 14px; font-weight: 500; padding: 10px 15px;">Ingrese al menos 2 caracteres para buscar</li>`;
            listaResultados.style.display = 'block';
            return;
        }

        fetch(`/buscar-estudiante-ajax/?q=${encodeURIComponent(query)}&tipo=${tipo}`)
            .then(res => res.json())
            .then(data => {
                listaResultados.innerHTML = '';

                if (data.length === 0) {
                    listaResultados.innerHTML = `<li class="list-group-item text-muted" style="font-size: 14px; padding: 10px 15px;">No se encontraron estudiantes</li>`;
                    listaResultados.style.display = 'block';
                    return;
                }

                data.forEach(estudiante => {
                    const li = document.createElement('li');
                    li.className = 'list-group-item list-group-item-action';
                    li.style.cursor = 'pointer';
                    li.style.fontSize = '14px';
                    li.style.padding = '10px 15px';
                    li.innerHTML = `<strong>${estudiante.dni}</strong> - ${estudiante.nombre_completo}`;
                    
                    // Busca esta sección dentro del click del estudiante:
li.addEventListener('click', function () {
    estudianteIdHidden.value = estudiante.id;
    estudianteNombreInput.value = estudiante.nombre_completo;
    estudianteNombreInput.style.color = '#1e293b';
    
    inputBuscar.value = '';
    listaResultados.innerHTML = '';
    listaResultados.style.display = 'none';
    if (btnAsignar) btnAsignar.disabled = false;

    // === NUEVA LÓGICA: Cargar turnos aptos para el estudiante ===
    const comboTurnos = document.getElementById('turno_id');
    if (comboTurnos) {
        // Dejamos el combo en estado de carga temporal
        comboTurnos.innerHTML = '<option value="" disabled selected>Cargando turnos disponibles para el alumno...</option>';
        
        fetch(`/cargar-turnos-estudiante-ajax/?estudiante_id=${estudiante.id}`)
            .then(res => res.json())
            .then(turnos => {
                comboTurnos.innerHTML = ''; // Limpiamos
                
                if (turnos.length === 0) {
                    comboTurnos.innerHTML = '<option value="" disabled selected>No hay turnos disponibles para la edad de este alumno</option>';
                    return;
                }
                
                // Agregamos la opción por defecto
                comboTurnos.innerHTML = '<option value="" disabled selected>Seleccione un turno disponible...</option>';
                
                // Inyectamos solo los turnos que devolvió el servidor
                turnos.forEach(t => {
                    const opt = document.createElement('option');
                    opt.value = t.id;
                    opt.textContent = t.texto;

                    opt.dataset.costoMatricula = t.costo_matricula;
                    opt.dataset.periodoId = t.periodo_id;
                    opt.dataset.periodoNombre = t.periodo_nombre;
                    opt.dataset.categoriaNombre = t.categoria_nombre;

                    comboTurnos.appendChild(opt);
                });
            })
            .catch(err => {
                console.error('Error al cargar turnos:', err);
                comboTurnos.innerHTML = '<option value="" disabled selected>Error al cargar los turnos</option>';
            });
    }
});

                    listaResultados.appendChild(li);
                });

                listaResultados.style.display = 'block';
            })
            .catch(err => console.error('Error al consultar estudiante:', err));
    }

    btnBuscar.addEventListener('click', ejecutarBusqueda);

    inputBuscar.addEventListener('keydown', function(e) {
        if (e.key === 'Enter') {
            e.preventDefault();
            ejecutarBusqueda();
        }
    });

    document.addEventListener('click', function (e) {
        if (e.target !== inputBuscar && e.target !== listaResultados && e.target !== btnBuscar && e.target !== comboTipo) {
            listaResultados.style.display = 'none';
        }
    });
}

// ---------------------------------------------------------
// 2. Filtrar Filas de la Tabla Principal
// ---------------------------------------------------------
function inicializarBuscadorTabla() {
    const buscador = document.getElementById('buscadorMatricula');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/buscar-matriculas-ajax/?q=${encodeURIComponent(this.value)}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="9" style="text-align: center; color: #64748b; padding: 20px;">
                                No se encontraron matrículas que coincidan con la búsqueda.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(m => {
                    const colorPago = m.estado_pago === 'Pagado' ? '#2ecc71' : '#e74c3c';
                    filas += `
                        <tr>
                            <td>${m.dni}</td>
                            <td>${m.estudiante}</td>
                            <td>${m.turno_horario}</td>
                            <td>${m.categoria_disciplina}</td>
                            <td>${m.periodo}</td>
                            <td>${m.fecha_matricula}</td>
                            <td>S/ ${parseFloat(m.monto).toFixed(2)}</td>
                            <td><span style="color: ${colorPago}; font-weight: 600;">${m.estado_pago}</span></td>
                            <td class="celda-acciones">
                                <a href="#" class="enlace-accion eliminar" title="Eliminar" onclick="confirmarEliminar(${m.id})">
                                    <i class="fa-solid fa-trash"></i>
                                </a>
                            </td>
                        </tr>
                    `;
                });

                document.getElementById('tablaMatriculas').innerHTML = filas;
            })
            .catch(err => console.error('Error al filtrar la tabla principal:', err));
    });
}

// ---------------------------------------------------------
// 3. Confirmación de Eliminación con SweetAlert2
// ---------------------------------------------------------
function confirmarEliminar(id) {
    Swal.fire({
        title: "¿Eliminar esta matrícula?",
        text: "Se revocará la inscripción del alumno en este turno. Esta acción no se puede deshacer.",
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
// 4. Mensajes Alert del Servidor (SweetAlert2)
// ---------------------------------------------------------
function mostrarMensajesDjango() {
    const contenedor = document.getElementById('django-messages');
    if (!contenedor) return;

    let mensajes = [];
    try {
        mensajes = JSON.parse(contenedor.textContent);
    } catch (e) {
        return;
    }

    // CORREGIDO: Aquí tenías "messages", cámbialo por "mensajes"
    mensajes.forEach(m => { 
        Swal.fire({
            title: m.tags === 'success' ? 'Éxito' : 'Error',
            text: m.texto,
            icon: m.tags === 'success' ? 'success' : 'error',
            confirmButtonText: 'Aceptar'
        });
    });
}

document.addEventListener('DOMContentLoaded', function () {
    inicializarBusquedaEstudianteModal();
    inicializarBuscadorTabla();
    mostrarMensajesDjango();

    document.getElementById('turno_id').addEventListener(
        'change',
        actualizarMontoPorTurno
    );
});

function actualizarMontoPorTurno() {
    const comboTurnos = document.getElementById('turno_id');
    const campoMonto = document.getElementById('monto');
    const campoPeriodo = document.getElementById('periodo');
    const campoCategoria = document.getElementById('categoria_nombre');

    const opcion = comboTurnos.options[comboTurnos.selectedIndex];

    if (!opcion || !opcion.dataset.costoMatricula) {
        campoMonto.value = '';
        campoCategoria.value = '';
        campoPeriodo.value = '';
        return;
    }

    const costo = opcion.dataset.costoMatricula.replace(',', '.');

    campoMonto.value = parseFloat(costo).toFixed(2);
    campoCategoria.value = opcion.dataset.categoriaNombre;

    campoPeriodo.value = opcion.dataset.periodoId;
}

function prepararModalRegistrar() {
    document.getElementById('modalTitulo').textContent = 'Registrar Nueva Matrícula';
    document.getElementById('formAccion').value = 'registrar';

    document.getElementById('matricula_id').value = '';
    document.getElementById('estudiante_id').value = '';

    document.getElementById('estudianteNombre').value =
        'Busque y seleccione un estudiante...';

    // Limpiar buscador
    document.getElementById('inputBuscarEstudianteModal').value = '';

    // Limpiar turno
    const comboTurnos = document.getElementById('turno_id');
    comboTurnos.innerHTML =
        '<option value="" disabled selected>Seleccione un turno disponible...</option>';

    // Limpiar categoría
    document.getElementById('categoria_nombre').value = '';

    // Limpiar periodo
    document.getElementById('periodo').selectedIndex = 0;

    // Limpiar fecha y monto
    ddocument.getElementById('fecha_matricula').value =
    new Date().toLocaleDateString('en-CA');
    document.getElementById('monto').value = '';

    document.getElementById('contenedorBuscadorEstudiante').style.display = 'block';

    document.getElementById('btnAsignar').disabled = true;
    document.getElementById('btnAsignar').textContent = 'Asignar Matrícula';
}

function prepararModalEditar(data) {
    document.getElementById('modalTitulo').textContent = 'Modificar Datos de Matrícula';
    document.getElementById('formAccion').value = 'editar';
    document.getElementById('matricula_id').value = data.id;
    document.getElementById('estudiante_id').value = data.estudiante_id;
    document.getElementById('estudianteNombre').value = data.estudiante_nombre;
    document.getElementById('fecha_matricula').value = data.fecha;

    document.getElementById('contenedorBuscadorEstudiante').style.display = 'none';

    const comboTurnos = document.getElementById('turno_id');

    comboTurnos.innerHTML = '<option value="" selected>Cargando turno...</option>';

    fetch(`/cargar-turnos-estudiante-ajax/?estudiante_id=${data.estudiante_id}`)
        .then(res => res.json())
        .then(turnos => {
            comboTurnos.innerHTML = '';

            turnos.forEach(t => {
                const opt = document.createElement('option');

                opt.value = t.id;
                opt.textContent = t.texto;
                opt.dataset.costoMatricula = t.costo_matricula;
                opt.dataset.periodoId = t.periodo_id;
                opt.dataset.periodoNombre = t.periodo_nombre;
                opt.dataset.categoriaNombre = t.categoria_nombre;

                comboTurnos.appendChild(opt);
            });

            comboTurnos.value = data.turno_id;

            if (comboTurnos.value) {
                actualizarMontoPorTurno();
            } else {
                comboTurnos.innerHTML = '<option value="">El turno ya no está disponible</option>';
                document.getElementById('monto').value = '';
                document.getElementById('periodo').value = '';
                document.getElementById('categoria_nombre').value = '';
            }
        })
        .catch(error => {
            console.error('Error al cargar el turno:', error);
            comboTurnos.innerHTML = '<option value="">Error al cargar el turno</option>';
        });

    document.getElementById('btnAsignar').disabled = false;
    document.getElementById('btnAsignar').textContent = 'Guardar Cambios';
}