function inicializarBuscadorMisHorarios() {
    const buscador = document.getElementById('buscadorMisHorarios');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/entrenador/buscar-mis-horarios/?q=${this.value}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="5" style="text-align: center; color: #64748b; padding: 20px;">
                                No hay turnos asignados que coincidan con la búsqueda.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(t => {
                    filas += `
                        <tr>
                            <td><strong>${t.nom_turno}</strong></td>
                            <td>${t.deporte}</td>
                            <td><span class="badge bg-success">${t.hora_inicio}</span></td>
                            <td><span class="badge bg-danger">${t.hora_fin}</span></td>
                            <td>${t.dias}</td>
                        </tr>
                    `;
                });

                document.getElementById('tablaMisHorarios').innerHTML = filas;
            })
            .catch(err => console.error('Error al filtrar horarios:', err));
    });
}

document.addEventListener('DOMContentLoaded', function () {
    inicializarBuscadorMisHorarios();
});