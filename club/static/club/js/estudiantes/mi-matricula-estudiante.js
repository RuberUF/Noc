document.addEventListener('DOMContentLoaded', function () {
    const btnCambio = document.getElementById('btnSolicitarCambio');
    
    if (btnCambio) {
        btnCambio.addEventListener('click', function () {
            Swal.fire({
                title: 'Atención al Estudiante',
                text: 'Para realizar cambios de turno, actualizaciones de datos o trámites de licencias, puedes comunicarte directamente con secretaría o enviarnos un mensaje de WhatsApp corporativo.',
                icon: 'info',
                confirmButtonText: 'Entendido',
                confirmButtonColor: '#0f172a'
            });
        });
    }
});

function descargarFichaPDF() {
    const elemento = document.getElementById('fichaPdfOficial');
    
    const opciones = {
        margin:       12,
        filename:     'Ficha_Matricula_Sporting_Club_Huaraz.pdf',
        image:        { type: 'jpeg', quality: 0.98 },
        html2canvas:  { scale: 2, useCORS: true },
        jsPDF:        { unit: 'mm', format: 'a4', orientation: 'portrait' }
    };

    // Genera y descarga el PDF con el logo y cabecera oficial
    html2pdf().set(opciones).from(elemento).save();
}