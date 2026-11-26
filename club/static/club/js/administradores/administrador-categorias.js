// administrador-categorias.js
// Lógica de la vista de Gestión de Categorias - Sporting Club Huaraz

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
// reemplaza el innerHTML de #tablaCategorias con filas nuevas;
// si pegáramos un listener por botón al cargar la página, esas
// filas nuevas nunca tendrían el evento y "Editar" no respondería.
// Con delegación, un solo listener cubre filas presentes y futuras.
// ---------------------------------------------------------
function inicializarBotonesEditar() {
    const tabla = document.getElementById('tablaCategorias');
    if (!tabla) return;

    tabla.addEventListener('click', function (e) {
        const btn = e.target.closest('.btnEditar');
        if (!btn) return;

        e.preventDefault();

        document.getElementById('edit_id').value = btn.dataset.id;
        document.getElementById('edit_categoria').value = btn.dataset.nom_categoria;
        document.getElementById('edit_edadmin').value = btn.dataset.edad_min;
        document.getElementById('edit_edadmax').value = btn.dataset.edad_max;

        const modal = new bootstrap.Modal(document.getElementById('modalEditar'));
        modal.show();
    });
}

// ---------------------------------------------------------
// 2. Buscador de categorias (AJAX)
//
// Las filas generadas aquí deben tener EXACTAMENTE la misma
// estructura (4 columnas) y los mismos data-* / onclick que
// las filas que renderiza Django, para que editar/eliminar
// funcionen igual en ambos casos.
// ---------------------------------------------------------
function inicializarBuscador() {
    const buscador = document.getElementById('buscadorCategoria');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/buscar-categorias/?q=${this.value}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="4" style="text-align: center; color: #64748b; padding: 20px;">
                                No se encontraron categorias que coincidan con la búsqueda.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(categoria => {
                    filas += `
                        <tr>
                            <td>${categoria.nom_categoria}</td>
                            <td>${categoria.edad_min}</td>
                            <td>${categoria.edad_max}</td>
                            <td class="celda-acciones">
                                <a href="#" class="enlace-accion editar btnEditar"
                                    data-id="${categoria.id}"
                                    data-nom_categoria="${categoria.nom_categoria}"
                                    data-edad_min="${categoria.edad_min}"
                                    data-edad_max="${categoria.edad_max}"
                                    title="Editar">
                                    <i class="fa-solid fa-pen-to-square"></i>
                                </a>
                                <a href="#"
                                    class="enlace-accion eliminar"
                                    title="Eliminar"
                                    onclick="confirmarEliminar(${categoria.id})">
                                    <i class="fa-solid fa-trash"></i>
                                </a>
                            </td>
                        </tr>
                    `;
                });

                document.getElementById('tablaCategorias').innerHTML = filas;
            })
            .catch(err => console.error('Error al buscar categorias:', err));
    });
}

function inicializarValidacionEdades() {
    const formularios = document.querySelectorAll(
        '#modalCategoria form, #modalEditar form'
    );

    formularios.forEach(formulario => {
        formulario.addEventListener('submit', function (e) {
            const edadMinInput = formulario.querySelector('[name="edad_minima"]');
            const edadMaxInput = formulario.querySelector('[name="edad_maxima"]');

            console.log('Formulario enviado');
            console.log('Edad mínima:', edadMinInput?.value);
            console.log('Edad máxima:', edadMaxInput?.value);

            if (!edadMinInput || !edadMaxInput) {
                console.error('No se encontraron los campos de edad.');
                return;
            }

            const edadMin = Number(edadMinInput.value);
            const edadMax = Number(edadMaxInput.value);

            if (
                edadMinInput.value === '' ||
                edadMaxInput.value === '' ||
                edadMin > edadMax
            ) {
                e.preventDefault();

                Swal.fire({
                    title: 'Edades incorrectas',
                    text: 'Completa ambas edades y verifica que la edad mínima no sea mayor que la máxima.',
                    icon: 'warning',
                    confirmButtonText: 'Aceptar'
                });
            }
        });
    });
}
// ---------------------------------------------------------
// 3. Confirmación y envío del formulario de eliminación
// ---------------------------------------------------------
function confirmarEliminar(id) {
    Swal.fire({
        title: "¿Eliminar categoria?",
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
// 4. Mensajes de Django (success/error) mostrados con SweetAlert2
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

// ---------------------------------------------------------
// Inicialización al cargar el DOM
// ---------------------------------------------------------
document.addEventListener('DOMContentLoaded', function () {
    inicializarBotonesEditar();
    inicializarBuscador();
    mostrarMensajesDjango();
    inicializarValidacionEdades();
});