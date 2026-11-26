// Capturamos los elementos con la nueva nomenclatura en español
const barraLateral = document.getElementById('menuLateral');
const contenidoPrincipal = document.getElementById('contenidoPrincipal');
const btnAlternarMenu = document.getElementById('alternarMenu');
const btnCerrarBarra = document.getElementById('cerrarBarra');

// Manejador del botón abrir/colapsar
btnAlternarMenu.addEventListener('click', () => {
    if (window.innerWidth > 768) {
        // En computadora colapsa o expande
        barraLateral.classList.toggle('colapsada');
        contenidoPrincipal.classList.toggle('expandido');
    } else {
        // En celular abre la pestaña sobrepuesta
        barraLateral.classList.toggle('activa');
    }
});

// Manejador de la 'X' para cerrar en celulares
btnCerrarBarra.addEventListener('click', () => {
    barraLateral.classList.remove('activa');
});

document.addEventListener('DOMContentLoaded', () => {
    const scrollGuardado = sessionStorage.getItem('scrollMenuLateral');
    if (scrollGuardado !== null) {
        barraLateral.scrollTop = parseInt(scrollGuardado);
    }
});

// 2. Antes de que el usuario navegue (clic en un link del menú), guardamos el scroll actual
barraLateral.querySelectorAll('a').forEach(link => {
    link.addEventListener('click', () => {
        sessionStorage.setItem('scrollMenuLateral', barraLateral.scrollTop);
    });
});