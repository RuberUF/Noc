// administrador-dashboard.js
// Renderizado dinámico de gráficos estadísticos con Chart.js para Sporting Club Huaraz

document.addEventListener('DOMContentLoaded', function () {
    // Verificar que los datos globales existan antes de inicializar
    if (!window.dashboardData) {
        console.error("No se encontraron los datos de inicialización del Dashboard.");
        return;
    }

    const datos = window.dashboardData;

    // ==========================================
    // 1. CONFIGURACIÓN: Gráfico de Flujo de Caja
    // ==========================================
    const ctxFinanzas = document.getElementById('graficoFinanzas');
    if (ctxFinanzas) {
        new Chart(ctxFinanzas, {
            type: 'bar',
            data: {
                labels: datos.meses,
                datasets: [
                    {
                        label: 'Ingresos (Pensiones/Matrículas)',
                        data: datos.ingresos,
                        backgroundColor: 'rgba(34, 197, 94, 0.75)', // Verde estético
                        borderColor: '#22c55e',
                        borderWidth: 1,
                        borderRadius: 5,
                    },
                    {
                        label: 'Egresos (Pagos Profesores)',
                        data: datos.egresos,
                        backgroundColor: 'rgba(239, 68, 68, 0.75)', // Rojo estético
                        borderColor: '#ef4444',
                        borderWidth: 1,
                        borderRadius: 5,
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { font: { family: 'Poppins, sans-serif', size: 12 } }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) { return 'S/. ' + value; }
                        }
                    }
                }
            }
        });
    }

    // ==========================================
    // 2. CONFIGURACIÓN: Gráfico de Alumnos por Deporte
    // ==========================================
    const ctxDeportes = document.getElementById('graficoDeportes');
    if (ctxDeportes) {
        new Chart(ctxDeportes, {
            type: 'doughnut', // Estilo dona para verse moderno
            data: {
                labels: datos.labelsDeportes,
                datasets: [{
                    data: datos.cantidadesDeportes,
                    backgroundColor: [
                        '#3b82f6', // Fútbol (Azul)
                        '#f59e0b', // Básquet (Ámbar)
                        '#ec4899', // Vóley (Rosa)
                        '#10b981', // Karate / Otro (Esmeralda)
                        '#6366f1', // Indigo
                        '#8b5cf6'  // Violeta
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
                        labels: { font: { family: 'Poppins, sans-serif', size: 11 } }
                    }
                }
            }
        });
    }
});