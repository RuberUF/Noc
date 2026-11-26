
"use strict";

// administrador-pagos-estudiantes.js
// Gestión de pagos de estudiantes - Sporting Club Huaraz

// ---------------------------------------------------------
// 1. Obtener token CSRF
// ---------------------------------------------------------
function getCookie(name) {
    let cookieValue = null;

    if (document.cookie && document.cookie !== "") {
        const cookies = document.cookie.split(";");

        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();

            if (cookie.substring(0, name.length + 1) === name + "=") {
                cookieValue = decodeURIComponent(
                    cookie.substring(name.length + 1)
                );
                break;
            }
        }
    }

    return cookieValue;
}

const csrftoken = getCookie("csrftoken");

// ---------------------------------------------------------
// 2. Utilidades para conceptos y meses
// ---------------------------------------------------------
function normalizarTexto(texto) {
    return (texto || "")
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase()
        .trim();
}

function clasificarConcepto(select) {
    if (!select || select.selectedIndex < 0) {
        return null;
    }

    const concepto = normalizarTexto(
        select.options[select.selectedIndex].text
    );

    if (concepto.includes("matr")) {
        return "matricula";
    }

    if (concepto.includes("mensual")) {
        return "mensualidad";
    }

    return null;
}

function convertirMonto(valor) {
    if (!valor) return "";

    let numero = String(valor).trim();

    if (numero.includes(",")) {
        numero = numero.replace(/\./g, "").replace(",", ".");
    }

    const resultado = Number(numero);

    return Number.isFinite(resultado)
        ? resultado.toFixed(2)
        : "";
}

function actualizarConceptoPago(prefijo) {
    const concepto = document.getElementById(
        prefijo ? "edit_concepto" : "fk_concepto_pago"
    );

    const monto = document.getElementById(
        prefijo ? "edit_monto" : "monto_pago"
    );

    const mes = document.getElementById(
        prefijo ? "edit_mes" : "mes_correspondiente"
    );

    const ayuda = document.getElementById(
        prefijo ? "editAyudaMontoPago" : "ayudaMontoPago"
    );

    if (!concepto || !monto || !mes) {
        return;
    }

    const clase = clasificarConcepto(concepto);

    // Obtener los costos de la matrícula seleccionada
    let costoMatricula = "";
    let costoMensualidad = "";

    if (prefijo === "") {
        const matricula = document.getElementById(
            "id_matricula_seleccionada"
        );

        if (matricula) {
            costoMatricula = matricula.dataset.costoMatricula;
            costoMensualidad = matricula.dataset.costoMensualidad;
        }
    } else {
        const matricula = document.getElementById("edit_matricula");

        if (matricula && matricula.selectedOptions.length > 0) {
            const opcion = matricula.selectedOptions[0];

            costoMatricula = opcion.dataset.costoMatricula;
            costoMensualidad = opcion.dataset.costoMensualidad;
        }
    }

    if (clase === "matricula") {
        monto.value = convertirMonto(costoMatricula);

        mes.value = "";
        mes.disabled = true;
        mes.required = false;

        if (ayuda) {
            ayuda.textContent = costoMatricula
                ? "Costo de matrícula del periodo seleccionado."
                : "Primero selecciona una matrícula.";
        }

    } else if (clase === "mensualidad") {
        monto.value = convertirMonto(costoMensualidad);

        mes.disabled = false;
        mes.required = true;

        if (ayuda) {
            ayuda.textContent = costoMensualidad
                ? "Costo de mensualidad del periodo seleccionado."
                : "Primero selecciona una matrícula.";
        }

    } else {
        monto.value = "";
        mes.value = "";
        mes.disabled = true;
        mes.required = false;

        if (ayuda) {
            ayuda.textContent =
                "Selecciona un concepto de matrícula o mensualidad.";
        }
    }
}
// ---------------------------------------------------------
// 3. Actualización automática del concepto y monto
// ---------------------------------------------------------
function inicializarImportesAutomaticos() {
    const conceptoRegistro = document.getElementById("fk_concepto_pago");
    const conceptoEdicion = document.getElementById("edit_concepto");

    if (conceptoRegistro) {
        conceptoRegistro.addEventListener("change", function () {
            actualizarConceptoPago("");
        });

        actualizarConceptoPago("");
    }

    if (conceptoEdicion) {
        conceptoEdicion.addEventListener("change", function () {
            actualizarConceptoPago("edit");
        });
    }

    const formularioRegistro = document.getElementById("formRegistrarPago");
    const formularioEdicion = document.getElementById("formEditarPago");

    if (formularioRegistro) {
        formularioRegistro.addEventListener("reset", function () {
            setTimeout(function () {
                actualizarConceptoPago("");
            }, 0);
        });
    }

    if (formularioEdicion) {
        formularioEdicion.addEventListener("reset", function () {
            setTimeout(function () {
                actualizarConceptoPago("edit");
            }, 0);
        });
    }
}

// ---------------------------------------------------------
// 4. Botones de edición
// ---------------------------------------------------------
function inicializarBotonesEditar() {
    const tabla = document.getElementById("tablaPagos");

    if (!tabla) {
        return;
    }

    tabla.addEventListener("click", function (e) {
        const btn = e.target.closest(".btnEditar");

        if (!btn) {
            return;
        }

        e.preventDefault();

        const matricula = document.getElementById("edit_matricula");
        const periodo = document.getElementById("edit_periodo");

        document.getElementById("edit_id").value = btn.dataset.id || "";

        matricula.value = btn.dataset.matricula || "";

        // Obtener los costos de la matrícula seleccionada
        const opcion = matricula.selectedOptions[0];

        if (opcion) {
            periodo.value = opcion.dataset.periodoId || "";

            // Si el pago tiene un periodo registrado, conservarlo
            if (btn.dataset.periodo) {
                periodo.value = btn.dataset.periodo;
            }
        }

        document.getElementById("edit_comprobante").value =
            btn.dataset.comprobante || "";

        document.getElementById("edit_tipo").value =
            btn.dataset.tipo || "";

        document.getElementById("edit_concepto").value =
            btn.dataset.concepto || "";

        document.getElementById("edit_mes").value =
            btn.dataset.mes || "";

        document.getElementById("edit_estado").value =
            btn.dataset.estado || "pendiente";

        const montoOriginal = btn.dataset.monto || "";

        let montoNormalizado = montoOriginal;

        if (montoNormalizado.includes(",")) {
            montoNormalizado = montoNormalizado
                .replace(/\./g, "")
                .replace(",", ".");
        }

        document.getElementById("edit_monto").value = montoNormalizado;

        // Restaurar el mes si es mensualidad
        const clase = clasificarConcepto(
            document.getElementById("edit_concepto")
        );

        if (clase === "mensualidad") {
            document.getElementById("edit_mes").value =
                btn.dataset.mes || "";
        }

        const elementoModal = document.getElementById("modalEditar");

        bootstrap.Modal.getOrCreateInstance(elementoModal).show();
    });
}
// ---------------------------------------------------------
// 5. Buscador de la tabla principal
// ---------------------------------------------------------
function inicializarBuscador() {
    const buscador = document.getElementById("buscadorPago");
    const tabla = document.getElementById("tablaPagos");

    if (!buscador || !tabla) {
        return;
    }

    let temporizador = null;
    let solicitudActual = null;

    buscador.addEventListener("input", function () {
        clearTimeout(temporizador);

        temporizador = setTimeout(async function () {
            if (solicitudActual) {
                solicitudActual.abort();
            }

            solicitudActual = new AbortController();

            try {
                const respuesta = await fetch(
                    `/buscar-pagos-estudiantes/?q=${encodeURIComponent(
                        buscador.value.trim()
                    )}`,
                    { signal: solicitudActual.signal }
                );

                if (!respuesta.ok) {
                    throw new Error("No se pudieron consultar los pagos.");
                }

                const datos = await respuesta.json();

                if (!Array.isArray(datos) || datos.length === 0) {
                    tabla.innerHTML = `
                        <tr>
                            <td colspan="11"
                                style="text-align:center; color:#64748b; padding:20px;">
                                No se encontraron pagos que coincidan con la búsqueda.
                            </td>
                        </tr>
                    `;
                    return;
                }

                tabla.innerHTML = datos.map(function (pago) {
                    let badgeEstado = "";

                    if (pago.estado === "validado") {
                        badgeEstado = `
                            <span class="badge text-bg-success"
                                style="background-color:#22c55e !important;">
                                Validado
                            </span>`;
                    } else if (pago.estado === "pendiente") {
                        badgeEstado = `
                            <span class="badge text-bg-warning"
                                style="background-color:#eab308 !important; color:#fff !important;">
                                Pendiente
                            </span>`;
                    } else {
                        badgeEstado = `
                            <span class="badge text-bg-danger"
                                style="background-color:#ef4444 !important;">
                                No Validado
                            </span>`;
                    }

                    const datosEdicion = {
                        id: pago.id,
                        matricula: pago.id_matricula,
                        periodo: pago.id_periodo || "",
                        monto: pago.monto,
                        tipo: pago.id_tipo_pago,
                        concepto: pago.id_concepto_pago,
                        mes: pago.mes_num || "",
                        comprobante: pago.comprobante,
                        estado: pago.estado
                    };

                    const atributos = Object.entries(datosEdicion)
                        .map(([clave, valor]) => {
                            return `data-${clave}="${escaparAtributo(valor)}"`;
                        })
                        .join(" ");

                    return `
                        <tr>
                            <td><strong>${escaparHTML(pago.estudiante)}</strong></td>
                            <td>${escaparHTML(pago.deporte)}</td>
                            <td>
                                <span class="badge bg-dark">
                                    ${escaparHTML(pago.codigo_pago || "Sin código")}
                                </span>
                            </td>
                            <td>
                                <span class="badge bg-secondary">
                                    ${escaparHTML(pago.comprobante)}
                                </span>
                            </td>
                            <td><strong>S/ ${escaparHTML(pago.monto)}</strong></td>
                            <td>
                                <small>
                                    ${escaparHTML(pago.concepto)}
                                    <br>
                                    <span class="text-muted">
                                        (${escaparHTML(pago.tipo_pago)})
                                    </span>
                                </small>
                            </td>
                            <td>${escaparHTML(pago.periodo || "Sin periodo")}</td>
                            <td>${escaparHTML(pago.mes_txt || "N/A")}</td>
                            <td>${escaparHTML(pago.fecha || "—")}</td>
                            <td>${badgeEstado}</td>
                            <td class="celda-acciones">
                                <a href="#"
                                    class="enlace-accion editar btnEditar"
                                    ${atributos}
                                    title="Editar">
                                    <i class="fa-solid fa-pen-to-square"></i>
                                </a>
                                <a href="#"
                                    class="enlace-accion eliminar"
                                    title="Eliminar"
                                    onclick="confirmarEliminar('${escaparAtributo(pago.id)}'); return false;">
                                    <i class="fa-solid fa-trash"></i>
                                </a>
                            </td>
                        </tr>
                    `;
                }).join("");

            } catch (error) {
                if (error.name !== "AbortError") {
                    console.error("Error al buscar pagos:", error);
                }
            }
        }, 250);
    });
}

// ---------------------------------------------------------
// 6. Protección al insertar datos en HTML
// ---------------------------------------------------------
function escaparHTML(valor) {
    return String(valor ?? "").replace(/[&<>"']/g, function (caracter) {
        const entidades = {
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        };

        return entidades[caracter];
    });
}

function escaparAtributo(valor) {
    return escaparHTML(valor);
}

// ---------------------------------------------------------
// 7. Búsqueda de estudiantes matriculados
// ---------------------------------------------------------
function inicializarBusquedaMatriculaModal() {
    const comboCriterio = document.getElementById(
        "criterioBusquedaMatricula"
    );
    const inputValor = document.getElementById("inputValorMatricula");
    const btnBuscar = document.getElementById("btnBuscarMatricula");
    const contenedorResultado = document.getElementById(
        "contenedorResultadoBusqueda"
    );
    const hiddenMatriculaId = document.getElementById(
        "id_matricula_seleccionada"
    );

    if (
        !comboCriterio ||
        !inputValor ||
        !btnBuscar ||
        !contenedorResultado ||
        !hiddenMatriculaId
    ) {
        return;
    }

    comboCriterio.addEventListener("change", function () {
        inputValor.placeholder = this.value === "dni"
            ? "Ingrese 8 dígitos del DNI..."
            : "Ingrese nombre o apellido...";

        inputValor.value = "";
        inputValor.focus();
    });

    let listaFlotante = document.getElementById(
        "resultadosMatriculaFlotante"
    );

    if (!listaFlotante) {
        listaFlotante = document.createElement("ul");
        listaFlotante.id = "resultadosMatriculaFlotante";
        listaFlotante.className =
            "list-group position-absolute w-100 shadow";
        listaFlotante.style.display = "none";
        listaFlotante.style.top = "100%";
        listaFlotante.style.left = "0";
        listaFlotante.style.zIndex = "1060";

        inputValor.parentElement.style.position = "relative";
        inputValor.parentElement.appendChild(listaFlotante);
    }

    function ejecutarBusquedaMatricula() {
        const valor = inputValor.value.trim();
        const criterio = comboCriterio.value;

        if (valor.length < 2) {
            listaFlotante.innerHTML = `
                <li class="list-group-item text-danger small">
                    Ingresa al menos 2 caracteres.
                </li>`;
            listaFlotante.style.display = "block";
            return;
        }

        fetch(
            `/pagos/buscar-matricula/?criterio=${encodeURIComponent(criterio)}&valor=${encodeURIComponent(valor)}`
        )
            .then(function (respuesta) {
                if (!respuesta.ok) {
                    throw new Error("Error al buscar matrículas.");
                }
                return respuesta.json();
            })
            .then(function (datos) {
                listaFlotante.innerHTML = "";

                if (!datos.resultados || datos.resultados.length === 0) {
                    listaFlotante.innerHTML = `
                        <li class="list-group-item text-muted small">
                            No se encontraron estudiantes matriculados.
                        </li>`;
                    listaFlotante.style.display = "block";
                    return;
                }

                datos.resultados.forEach(function (matricula) {
                    const li = document.createElement("li");
                    li.className =
                        "list-group-item list-group-item-action small";
                    li.style.cursor = "pointer";

                    const nombre = document.createElement("strong");
                    nombre.textContent = matricula.nombre_completo;

                    const detalle = document.createElement("span");
                    detalle.textContent =
                        `DNI: ${matricula.dni} — Deporte: ${matricula.deporte}`;

                    li.appendChild(nombre);
                    li.appendChild(document.createElement("br"));
                    li.appendChild(detalle);

                    li.addEventListener("click", function () {
                        hiddenMatriculaId.value = matricula.id;

                        // Guardar los costos de la matrícula seleccionada
                        hiddenMatriculaId.dataset.costoMatricula =
                            matricula.costo_matricula;

                        hiddenMatriculaId.dataset.costoMensualidad =
                            matricula.costo_mensualidad;

                        hiddenMatriculaId.dataset.periodoId =
                            matricula.periodo_id;

                        // Seleccionar el periodo correspondiente
                        const selectPeriodo = document.getElementById("fk_periodos");

                        if (selectPeriodo) {
                            selectPeriodo.value = matricula.periodo_id;
                        }

                        contenedorResultado.className =
                            "p-2 border rounded bg-success-subtle border-success text-success-emphasis small mb-2";

                        contenedorResultado.textContent =
                            `Seleccionado: ${matricula.nombre_completo} ` +
                            `(DNI: ${matricula.dni}) — Deporte: ${matricula.deporte}`;

                        inputValor.value = "";
                        listaFlotante.innerHTML = "";
                        listaFlotante.style.display = "none";

                        // Actualizar el monto según el concepto seleccionado
                        actualizarConceptoPago("");
                    });

                    listaFlotante.appendChild(li);
                });

                listaFlotante.style.display = "block";
            })
            .catch(function (error) {
                console.error("Error al buscar matrículas:", error);
            });
    }

    btnBuscar.addEventListener("click", ejecutarBusquedaMatricula);

    inputValor.addEventListener("keydown", function (e) {
        if (e.key === "Enter") {
            e.preventDefault();
            ejecutarBusquedaMatricula();
        }
    });

    document.addEventListener("click", function (e) {
        if (
            !listaFlotante.contains(e.target) &&
            e.target !== inputValor &&
            e.target !== btnBuscar &&
            e.target !== comboCriterio
        ) {
            listaFlotante.style.display = "none";
        }
    });

    // Evitar registrar accidentalmente una matrícula anterior.
    inputValor.addEventListener("input", function () {
        hiddenMatriculaId.value = "";
        contenedorResultado.className =
            "p-2 border rounded bg-light text-muted small mt-2";
        contenedorResultado.textContent =
            "Vuelve a buscar y seleccionar un estudiante matriculado.";
    });
}

// ---------------------------------------------------------
// 8. Confirmación de eliminación
// ---------------------------------------------------------
function confirmarEliminar(id) {
    if (typeof Swal === "undefined") {
        if (confirm("¿Deseas eliminar este registro de pago?")) {
            enviarEliminacion(id);
        }
        return;
    }

    Swal.fire({
        title: "¿Eliminar registro de pago?",
        text: "Esta acción eliminará permanentemente el pago seleccionado.",
        icon: "warning",
        showCancelButton: true,
        confirmButtonText: "Sí, eliminar pago",
        cancelButtonText: "Cancelar"
    }).then(function (resultado) {
        if (resultado.isConfirmed) {
            enviarEliminacion(id);
        }
    });
}

function enviarEliminacion(id) {
    const form = document.createElement("form");
    form.method = "POST";
    form.action = "";

    const campos = {
        csrfmiddlewaretoken: csrftoken,
        accion: "eliminar",
        id: id
    };

    Object.entries(campos).forEach(function ([nombre, valor]) {
        const input = document.createElement("input");
        input.type = "hidden";
        input.name = nombre;
        input.value = valor ?? "";
        form.appendChild(input);
    });

    document.body.appendChild(form);
    form.submit();
}

// ---------------------------------------------------------
// 9. Mensajes de Django
// ---------------------------------------------------------
function mostrarMensajesDjango() {
    const contenedor = document.getElementById("django-messages");

    if (!contenedor) {
        return;
    }

    let mensajes;

    try {
        mensajes = JSON.parse(contenedor.textContent);
    } catch (error) {
        console.error("No se pudieron interpretar los mensajes:", error);
        return;
    }

    mensajes.forEach(function (mensaje) {
        const exito = (mensaje.tags || "").includes("success");
        const advertencia = (mensaje.tags || "").includes("warning");
        const error = (mensaje.tags || "").includes("error");

        if (typeof Swal !== "undefined") {
            Swal.fire({
                title: exito
                    ? "Completado"
                    : advertencia
                        ? "Atención"
                        : "Aviso del sistema",
                text: mensaje.texto,
                icon: exito
                    ? "success"
                    : advertencia
                        ? "warning"
                        : error
                            ? "error"
                            : "info",
                confirmButtonText: "Aceptar"
            });
        } else {
            alert(mensaje.texto);
        }
    });
}

document.getElementById("edit_matricula")?.addEventListener("change", function () {
    const periodo = document.getElementById("edit_periodo");
    const opcion = this.selectedOptions[0];

    if (opcion && periodo) {
        periodo.value = opcion.dataset.periodoId;
    }

    actualizarConceptoPago("edit");
    // Recuperar el monto originalmente registrado
});

// ---------------------------------------------------------
// 10. Inicialización
// ---------------------------------------------------------
document.addEventListener("DOMContentLoaded", function () {
    inicializarBotonesEditar();
    inicializarBuscador();
    inicializarBusquedaMatriculaModal();
    inicializarImportesAutomaticos();
    mostrarMensajesDjango();
});
