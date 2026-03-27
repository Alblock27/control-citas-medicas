// ============================================================
// SCRIPT DE CONFIRMACIÃN DE CANCELACIÃN CON SWEETALERT2
// Archivo: static/js/cancel_confirmation.js
// ============================================================

document.addEventListener('DOMContentLoaded', function() {
    // Verificar si SweetAlert2 está disponible
    if (typeof Swal === 'undefined') {
        console.error('SweetAlert2 no está cargado. Por favor incluye la biblioteca.');
        return;
    }

    // Función para mostrar confirmación de cancelación
    function confirmarCancelacion(url) {
        Swal.fire({
            title: '¿Estás seguro?',
            text: "Se perderán todos los cambios no guardados",
            icon: 'warning',
            showCancelButton: true,
            confirmButtonColor: '#3085d6',
            cancelButtonColor: '#d33',
            confirmButtonText: 'Sí, cancelar',
            cancelButtonText: 'No, continuar editando',
            reverseButtons: true
        }).then((result) => {
            if (result.isConfirmed) {
                window.location.href = url;
            }
        });
    }

    // Interceptar todos los botones de cancelar
    const cancelButtons = document.querySelectorAll('a.btn-danger[href*="listar"]');
    
    cancelButtons.forEach(button => {
        const originalHref = button.getAttribute('href');
        
        // Remover el href para evitar navegación directa
        button.removeAttribute('href');
        button.style.cursor = 'pointer';
        
        // Agregar evento click
        button.addEventListener('click', function(e) {
            e.preventDefault();
            confirmarCancelacion(originalHref);
        });
    });
});

// ============================================================
// REEMPLAZO DE ALERTAS NATIVAS POR SWEETALERT2
// ============================================================

// Sobrescribir alert() nativo
window.alert = function(message) {
    Swal.fire({
        title: 'Información',
        text: message,
        icon: 'info',
        confirmButtonText: 'Aceptar',
        confirmButtonColor: '#3085d6'
    });
};

// Sobrescribir confirm() nativo
window.confirm = function(message) {
    return new Promise((resolve) => {
        Swal.fire({
            title: '¿Estás seguro?',
            text: message,
            icon: 'question',
            showCancelButton: true,
            confirmButtonColor: '#3085d6',
            cancelButtonColor: '#d33',
            confirmButtonText: 'Sí',
            cancelButtonText: 'No',
            reverseButtons: true
        }).then((result) => {
            resolve(result.isConfirmed);
        });
    });
};

// Función helper para mostrar mensajes de éxito
window.mostrarExito = function(mensaje) {
    Swal.fire({
        title: '¡Éxito!',
        text: mensaje,
        icon: 'success',
        confirmButtonText: 'Aceptar',
        confirmButtonColor: '#28a745',
        timer: 3000,
        timerProgressBar: true
    });
};

// Función helper para mostrar mensajes de error
window.mostrarError = function(mensaje) {
    Swal.fire({
        title: 'Error',
        text: mensaje,
        icon: 'error',
        confirmButtonText: 'Aceptar',
        confirmButtonColor: '#dc3545'
    });
};

// Función helper para mostrar mensajes de advertencia
window.mostrarAdvertencia = function(mensaje) {
    Swal.fire({
        title: 'Advertencia',
        text: mensaje,
        icon: 'warning',
        confirmButtonText: 'Aceptar',
        confirmButtonColor: '#ffc107'
    });
};