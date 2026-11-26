function inicializarBuscadorMiAsistencia() {
    const buscador = document.getElementById('buscadorMiAsistencia');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/entrenador/buscar-mi-asistencia/?q=${this.value}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="5" style="text-align: center; color: #64748b; padding: 20px;">
                                No hay registros que coincidan con la búsqueda.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(h => {
                    // Determinar una clase simple de color visual según el texto del estado
                    let estadoLower = h.estado.toLowerCase();
                    let badgeClass = 'bg-danger';
                    if (estadoLower.includes('asist')) badgeClass = 'bg-success';
                    else if (estadoLower.includes('tard')) badgeClass = 'bg-warning';

                    filas += `
                        <tr>
                            <td><strong>${h.fecha_texto}</strong></td>
                            <td>${h.hora_texto}</td>
                            <td>${h.nom_turno}</td>
                            <td><span class="badge ${badgeClass}">${h.estado}</span></td>
                            <td>${h.observacion}</td>
                        </tr>
                    `;
                });

                document.getElementById('tablaHistorialPropio').innerHTML = filas;
            })
            .catch(err => console.error('Error al filtrar mi asistencia:', err));
    });
}

document.addEventListener('DOMContentLoaded', function () {
    inicializarBuscadorMiAsistencia();
});