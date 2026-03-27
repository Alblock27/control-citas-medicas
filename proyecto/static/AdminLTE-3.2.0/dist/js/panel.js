// main.js - Archivo JavaScript principal del sistema
document.addEventListener('DOMContentLoaded', function() {
  
  // Configuración de SweetAlert2
  const Toast = Swal.mixin({
    toast: true,
    position: 'top-end',
    showConfirmButton: false,
    timer: 3000,
    timerProgressBar: true,
    didOpen: (toast) => {
      toast.addEventListener('mouseenter', Swal.stopTimer)
      toast.addEventListener('mouseleave', Swal.resumeTimer)
    }
  });

  // Confirmación para cerrar sesión
  const salirBtn = document.querySelector('a[href*="salir"]');
  if (salirBtn) {
    salirBtn.addEventListener('click', function(e) {
      e.preventDefault();
      Swal.fire({
        title: '¿Cerrar sesión?',
        text: '¿Estás seguro que deseas cerrar la sesión?',
        icon: 'warning',
        showCancelButton: true,
        confirmButtonColor: '#3085d6',
        cancelButtonColor: '#d33',
        confirmButtonText: 'Sí, cerrar sesión',
        cancelButtonText: 'Cancelar',
        reverseButtons: true
      }).then((result) => {
        if (result.isConfirmed) {
          window.location.href = salirBtn.href;
        }
      });
    });
  }

  // Confirmación para eliminar registros
  document.querySelectorAll('.eliminar-btn').forEach(function(btn) {
    btn.addEventListener('click', function(e) {
      if (btn.hasAttribute('disabled')) return;
      e.preventDefault();
      
      Swal.fire({
        title: '¿Eliminar registro?',
        text: 'Esta acción no se puede deshacer',
        icon: 'warning',
        showCancelButton: true,
        confirmButtonColor: '#d33',
        cancelButtonColor: '#3085d6',
        confirmButtonText: 'Sí, eliminar',
        cancelButtonText: 'Cancelar',
        reverseButtons: true
      }).then((result) => {
        if (result.isConfirmed) {
          // Mostrar loading mientras se procesa
          Swal.fire({
            title: 'Eliminando...',
            text: 'Por favor espera',
            allowOutsideClick: false,
            allowEscapeKey: false,
            showConfirmButton: false,
            willOpen: () => {
              Swal.showLoading();
            }
          });
          window.location.href = btn.href;
        }
      });
    });
  });

  // Confirmación para formularios de agregar
  document.querySelectorAll('form[data-confirm="agregar"]').forEach(function(form) {
    form.addEventListener('submit', function(e) {
      e.preventDefault();
      
      Swal.fire({
        title: '¿Guardar registro?',
        text: '¿Deseas guardar este nuevo registro?',
        icon: 'question',
        showCancelButton: true,
        confirmButtonColor: '#28a745',
        cancelButtonColor: '#6c757d',
        confirmButtonText: 'Sí, guardar',
        cancelButtonText: 'Cancelar',
        reverseButtons: true
      }).then((result) => {
        if (result.isConfirmed) {
          // Mostrar loading mientras se procesa
          Swal.fire({
            title: 'Guardando...',
            text: 'Por favor espera',
            allowOutsideClick: false,
            allowEscapeKey: false,
            showConfirmButton: false,
            willOpen: () => {
              Swal.showLoading();
            }
          });
          form.submit();
        }
      });
    });
  });

  // Confirmación para formularios de editar
  document.querySelectorAll('form[data-confirm="editar"]').forEach(function(form) {
    form.addEventListener('submit', function(e) {
      e.preventDefault();
      
      Swal.fire({
        title: '¿Actualizar registro?',
        text: '¿Deseas guardar los cambios realizados?',
        icon: 'question',
        showCancelButton: true,
        confirmButtonColor: '#007bff',
        cancelButtonColor: '#6c757d',
        confirmButtonText: 'Sí, actualizar',
        cancelButtonText: 'Cancelar',
        reverseButtons: true
      }).then((result) => {
        if (result.isConfirmed) {
          // Mostrar loading mientras se procesa
          Swal.fire({
            title: 'Actualizando...',
            text: 'Por favor espera',
            allowOutsideClick: false,
            allowEscapeKey: false,
            showConfirmButton: false,
            willOpen: () => {
              Swal.showLoading();
            }
          });
          form.submit();
        }
      });
    });
  });

  // Función auxiliar para mostrar toast de éxito
  window.showSuccessToast = function(message) {
    Toast.fire({
      icon: 'success',
      title: message
    });
  };

  // Función auxiliar para mostrar toast de error
  window.showErrorToast = function(message) {
    Toast.fire({
      icon: 'error',
      title: message
    });
  };

  // Función auxiliar para mostrar toast de advertencia
  window.showWarningToast = function(message) {
    Toast.fire({
      icon: 'warning',
      title: message
    });
  };

  // Función auxiliar para mostrar toast de información
  window.showInfoToast = function(message) {
    Toast.fire({
      icon: 'info',
      title: message
    });
  };
});