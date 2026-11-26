function inicializarBuscadorMisCategorias() {
    const buscador = document.getElementById('buscadorMisCategorias');
    if (!buscador) return;

    buscador.addEventListener('keyup', function () {
        fetch(`/entrenador/buscar-mis-categorias/?q=${this.value}`)
            .then(response => response.json())
            .then(data => {
                let filas = '';

                if (data.length === 0) {
                    filas = `
                        <tr>
                            <td colspan="2" style="text-align: center; color: #64748b; padding: 20px;">
                                No hay categorías que coincidan con la búsqueda.
                            </td>
                        </tr>
                    `;
                }

                data.forEach((c, index) => {
                    filas += `
                        <tr>
                            <td>${index + 1}</td>
                            <td><strong>${c.nom_deporte}</strong></td>
                        </tr>
                    `;
                });

                document.getElementById('tablaMisCategorias').innerHTML = filas;
            })
            .catch(err => console.error('Error al filtrar categorías:', err));
    });
}

document.addEventListener('DOMContentLoaded', function () {
    inicializarBuscadorMisCategorias();
});