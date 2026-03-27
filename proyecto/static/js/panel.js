document.addEventListener('DOMContentLoaded', function() {
    // 1. Verificamos si existe el marcador de bienvenida
    if (localStorage.getItem('mostrarBienvenida') === 'true') {
        
        // 2. Ejecutamos el SweetAlert usando la variable global
        Swal.fire({
            title: '¡Hola ' + window.usuarioNombre + '!',
            text: 'El sistema de gestión de citas médicas está listo para ayudarte a administrar tus citas, pacientes y consultas de manera eficiente.',
            icon: 'success',
            confirmButtonText: 'Comenzar',
            confirmButtonColor: '#2563eb',
            timer: 5000,
            timerProgressBar: true,
            showClass: {
                popup: 'animate__animated animate__fadeInDown'
            }
        });

        // 3. Borramos el marcador para que no se repita al refrescar la página
        localStorage.removeItem('mostrarBienvenida');
    }
});