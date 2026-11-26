// entrenador-dashboard.js
// Manejo de gráficos para el portal docente de Sporting Club Huaraz

document.addEventListener('DOMContentLoaded', function () {
    if (!window.entrenadorDashboardData) {
        console.error("No se encontraron los datos de inicialización del Dashboard del Entrenador.");
        return;
    }

    const datos = window.entrenadorDashboardData;

    // ==========================================
    // 1. CONFIGURACIÓN: Gráfico de Líneas de Asistencia
    // ==========================================
    const ctxAsistencia = document.getElementById('graficoAsistenciaAlumnos');
    if (ctxAsistencia) {
        new Chart(ctxAsistencia, {
            type: 'line', // Curva fluida para asistencias
            data: {
                labels: datos.meses,
                datasets: [{
                    label: 'Cantidad de Alumnos que Asistieron',
                    data: datos.asistencias,
                    backgroundColor: 'rgba(59, 130, 246, 0.2)',
                    borderColor: '#3b82f6',
                    borderWidth: 3,
                    tension: 0.3, // Suavizado de líneas
                    fill: true,
                    pointBackgroundColor: '#1e293b',
                    pointRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { font: { family: 'Montserrat, sans-serif', size: 12 } }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) { return value + ' asist.'; }
                        }
                    }
                }
            }
        });
    }

    // ==========================================
    // 2. CONFIGURACIÓN: Gráfico de Alumnos por Categoría
    // ==========================================
    const ctxCategorias = document.getElementById('graficoCategoriasProfesor');
    if (ctxCategorias) {
        new Chart(ctxCategorias, {
            type: 'doughnut',
            data: {
                labels: datos.labelsCategorias,
                datasets: [{
                    data: datos.cantidadesCategorias,
                    backgroundColor: [
                        '#a855f7', // Violeta
                        '#3b82f6', // Azul
                        '#10b981', // Esmeralda
                        '#f59e0b', // Ámbar
                        '#ec4899'  // Rosa
                    ],
                    borderWidth: 2,
                    borderColor: '#ffffff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: { font: { family: 'Montserrat, sans-serif', size: 11 } }
                    }
                }
            }
        });
    }
});