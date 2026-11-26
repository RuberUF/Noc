function inicializarBuscadorMisHonorarios() {
    const buscador = document.getElementById('buscadorMisHonorarios');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/entrenador/buscar-mis-honorarios/?q=${this.value}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="4" style="text-align: center; color: #64748b; padding: 20px;">
                                No hay boletas de pago que coincidan con los términos de búsqueda.
                            </td>
                        </tr>
                    `;
                }

                data.forEach(p => {
                    filas += `
                        <tr>
                            <td><strong>${p.nro_boleta}</strong></td>
                            <td>${p.fecha_pago}</td>
                            <td><span class="badge bg-secondary" style="background-color: #64748b;">${p.tipo_pago}</span></td>
                            <td><span style="color: #10b981; font-weight: 600;">S/ ${p.monto}</span></td>
                        </tr>
                    `;
                });

                document.getElementById('tablaMisHonorarios').innerHTML = filas;
            })
            .catch(err => console.error('Error al filtrar el historial de pagos:', err));
    });
}

document.addEventListener('DOMContentLoaded', function () {
    inicializarBuscadorMisHonorarios();
});