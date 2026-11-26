function inicializarBuscadorAsistencias() {
    const buscador = document.getElementById('buscadorAsistenciasEstudiante');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/estudiante/buscar-asistencias/?q=${this.value}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="3" style="text-align: center; color: #64748b; padding: 20px;">
                                No se encontraron registros coincidentes.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(a => {
                    let estadoLower = a.estado.toLowerCase();
                    let badgeClass = 'bg-warning';
                    
                    if (estadoLower.includes('asist')) {
                        badgeClass = 'bg-success';
                    } else if (estadoLower.includes('falt')) {
                        badgeClass = 'bg-danger';
                    }

                    filas += `
                        <tr>
                            <td><strong>${a.fecha}</strong></td>
                            <td>${a.turno}</td>
                            <td><span class="badge ${badgeClass}">${a.estado}</span></td>
                        </tr>
                    `;
                });

                document.getElementById('tablaAsistenciasEstudiante').innerHTML = filas;
            })
            .catch(err => console.error('Error al filtrar asistencias:', err));
    });
}

document.addEventListener('DOMContentLoaded', function () {
    inicializarBuscadorAsistencias();
});