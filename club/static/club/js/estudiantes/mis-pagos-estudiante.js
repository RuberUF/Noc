function inicializarBuscadorPagos() {
    const buscador = document.getElementById('buscadorPagosEstudiante');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/estudiante/buscar-pagos/?q=${this.value}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="5" style="text-align: center; color: #64748b; padding: 25px;">
                                No se encontraron registros de pago.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(p => {
                    let estadoLower = p.estado.toLowerCase();
                    let badgeClass = estadoLower.includes('pag') ? 'bg-success' : 'bg-danger';

                    filas += `
                        <tr>
                            <td>#${p.id}</td>
                            <td><strong>${p.concepto}</strong></td>
                            <td>S/ ${p.monto.toFixed(2)}</td>
                            <td>${p.fecha}</td>
                            <td><span class="badge ${badgeClass}">${p.estado}</span></td>
                        </tr>
                    `;
                });

                document.getElementById('tablaPagosEstudiante').innerHTML = filas;
            })
            .catch(err => console.error('Error al filtrar pagos:', err));
    });
}

document.addEventListener('DOMContentLoaded', function () {
    inicializarBuscadorPagos();
});