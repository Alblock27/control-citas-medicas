// login.js

// Variables globales para recuperación
let usuarioRecuperar = '';

// FUNCION: Muestra mensajes de Django como SweetAlerts
document.addEventListener('DOMContentLoaded', function() {
    // Los mensajes se pasan como window.DJANGO_MESSAGES desde el template
    if (window.DJANGO_MESSAGES && window.DJANGO_MESSAGES.length > 0) {
        window.DJANGO_MESSAGES.forEach(function(msg) {
            let iconType = '';
            let titleText = '';

            if (msg.tags === 'success') {
                iconType = 'success';
                titleText = '¡Éxito!';
            } else if (msg.tags === 'error') {
                iconType = 'error';
                titleText = '¡Error!';
            } else if (msg.tags === 'warning') {
                iconType = 'warning';
                titleText = '¡Advertencia!';
            } else {
                iconType = 'info';
                titleText = 'Información';
            }

            Swal.fire({
                icon: iconType,
                title: titleText,
                text: msg.message,
                confirmButtonColor: '#2563eb'
            });
        });
    }
});

// Validación formulario de registro
$(document).ready(function() {
    $('#id_contraseña').on('input', function() {
        if (this.value.length > 8) {
            this.value = this.value.slice(0, 8);
        }
    });
    
    $('#id_nombre_usuario, #id_contraseña, #id_rol, #id_pregunta1, #id_pregunta2, #id_pregunta3').on('input change', function() {
        let usuario = $('#id_nombre_usuario').val().trim();
        let pass = $('#id_contraseña').val().trim();
        let rol = $('#id_rol').val();
        let p1 = $('#id_pregunta1').val().trim();
        let p2 = $('#id_pregunta2').val().trim();
        let p3 = $('#id_pregunta3').val().trim();
        let valid = true;
        let msg = '';
        $('#register-form .form-error').remove();
        
        if (!usuario) {
            msg = 'El usuario es obligatorio.';
            valid = false;
        } else if (usuario.length < 4) {
            msg = 'El usuario debe tener al menos 4 caracteres.';
            valid = false;
        } else if (!/^[a-zA-Z0-9_]+$/.test(usuario)) {
            msg = 'El usuario solo puede contener letras, números y guiones bajos.';
            valid = false;
        }
        
        if (!pass) {
            msg = 'La contraseña es obligatoria.';
            valid = false;
        } else if (pass.length !== 8) {
            msg = 'La contraseña debe tener exactamente 8 caracteres.';
            valid = false;
        }
        
        if (!rol) {
            msg = 'Debe seleccionar un rol.';
            valid = false;
        }
        
        if (!p1 || !p2 || !p3) {
            msg = 'Todas las preguntas de seguridad son obligatorias.';
            valid = false;
        }
        
        if (!valid) {
            $('#register-form button[type=submit]').prop('disabled', true);
            if(!$('#register-form .form-error').length) {
                $('#register-form').append('<div class="form-error text-danger mt-2">'+msg+'</div>');
            }
        } else {
            $('#register-form button[type=submit]').prop('disabled', false);
            $('#register-form .form-error').remove();
        }
    });
    
    $('#modalRegistro').on('show.bs.modal', function () {
        $('#register-form .form-error').remove();
        $('#register-form button[type=submit]').prop('disabled', false);
        $('#register-form')[0].reset();
    });

    // Validación login
    $('#login-form input').on('input', function() {
        let usuario = $('#username').val().trim();
        let pass = $('#password').val().trim();
        let valid = true;
        let msg = '';
        
        if (!usuario) {
            msg = 'El usuario es obligatorio.';
            valid = false;
        }
        if (!pass) {
            msg = 'La contraseña es obligatoria.';
            valid = false;
        }
        
        $('#login-form .form-error').remove();
        if (!valid) {
            $('#login-form button[type=submit]').prop('disabled', true);
            $('#login-form').append('<div class="form-error text-danger mt-2">'+msg+'</div>');
        } else {
            $('#login-form button[type=submit]').prop('disabled', false);
        }
    });
});

// Recuperación de contraseña - Paso 1
$('#form-step1').on('submit', function(e) {
    e.preventDefault();
    const usuario = $('#recuperar_usuario').val().trim();
    
    if (!usuario) {
        mostrarErrorRecuperar(['Ingrese un nombre de usuario']);
        return;
    }
    
    const CSRF_TOKEN = window.CSRF_TOKEN || document.querySelector('[name=csrfmiddlewaretoken]').value;
    
    $.ajax({
        url: '/verificar_usuario/',
        method: 'POST',
        data: {
            usuario: usuario,
            csrfmiddlewaretoken: CSRF_TOKEN
        },
        success: function(response) {
            if (response.existe) {
                usuarioRecuperar = usuario;
                $('#usuario_recuperar').val(usuario);
                cambiarPaso(2);
            } else {
                mostrarErrorRecuperar(['El usuario no existe']);
            }
        },
        error: function() {
            mostrarErrorRecuperar(['Error al verificar el usuario']);
        }
    });
});

// Recuperación de contraseña - Paso 2
$('#form-step2').on('submit', function(e) {
    e.preventDefault();
    
    const CSRF_TOKEN = window.CSRF_TOKEN || document.querySelector('[name=csrfmiddlewaretoken]').value;
    const formData = {
        usuario: usuarioRecuperar,
        respuesta1: $('#respuesta1').val().trim(),
        respuesta2: $('#respuesta2').val().trim(),
        respuesta3: $('#respuesta3').val().trim(),
        csrfmiddlewaretoken: CSRF_TOKEN
    };
    
    if (!formData.respuesta1 || !formData.respuesta2 || !formData.respuesta3) {
        mostrarErrorRecuperar(['Responde todas las preguntas']);
        return;
    }
    
    $.ajax({
        url: '/verificar_preguntas/',
        method: 'POST',
        data: formData,
        success: function(response) {
            if (response.correcto) {
                $('#usuario_final').val(usuarioRecuperar);
                cambiarPaso(3);
            } else {
                mostrarErrorRecuperar(['Las respuestas no son correctas']);
            }
        },
        error: function() {
            mostrarErrorRecuperar(['Error al verificar las respuestas']);
        }
    });
});

// Recuperación de contraseña - Paso 3
$('#form-step3').on('submit', function(e) {
    e.preventDefault();
    
    const nuevaPass = $('#nueva_contraseña').val();
    const confirmarPass = $('#confirmar_contraseña').val();
    
    if (nuevaPass.length !== 8) {
        mostrarErrorRecuperar(['La contraseña debe tener exactamente 8 caracteres']);
        return;
    }
    
    if (nuevaPass !== confirmarPass) {
        mostrarErrorRecuperar(['Las contraseñas no coinciden']);
        return;
    }
    
    const CSRF_TOKEN = window.CSRF_TOKEN || document.querySelector('[name=csrfmiddlewaretoken]').value;
    
    $.ajax({
        url: '/cambiar_contraseña_recuperar/',
        method: 'POST',
        data: {
            usuario: usuarioRecuperar,
            nueva_contraseña: nuevaPass,
            csrfmiddlewaretoken: CSRF_TOKEN
        },
        success: function(response) {
            if (response.success) {
                $('#modalRecuperar').modal('hide');
                Swal.fire({
                    icon: 'success',
                    title: '¡Contraseña Cambiada!',
                    text: 'Tu contraseña ha sido cambiada exitosamente. Ahora puedes iniciar sesión.',
                    confirmButtonColor: '#2563eb'
                }).then((result) => {
                    location.reload();
                });
            } else {
                mostrarErrorRecuperar([response.error || 'Error al cambiar la contraseña']);
            }
        },
        error: function() {
            mostrarErrorRecuperar(['Error al cambiar la contraseña']);
        }
    });
});

function cambiarPaso(paso) {
    ocultarErrorRecuperar();
    $('.recovery-step').hide();
    $('.step').removeClass('active completed');
    
    for (let i = 1; i < paso; i++) {
        $('#step' + i + '-indicator').addClass('completed');
    }
    
    $('#step' + paso).show();
    $('#step' + paso + '-indicator').addClass('active');
}

function volverPaso(paso) {
    cambiarPaso(paso);
}

function mostrarErrorRecuperar(errores) {
    const errorList = $('#recuperarErrorList');
    errorList.empty();
    errores.forEach(function(error) {
        errorList.append('<li>' + error + '</li>');
    });
    $('#recuperarError').show();
}

function ocultarErrorRecuperar() {
    $('#recuperarError').hide();
    $('#recuperarErrorList').empty();
}

// Reset modal al cerrar
$('#modalRecuperar').on('hidden.bs.modal', function () {
    cambiarPaso(1);
    $('#form-step1')[0].reset();
    $('#form-step2')[0].reset();
    $('#form-step3')[0].reset();
    usuarioRecuperar = '';
});

// Preloader en login
document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('login-form');
    const preloader = document.getElementById('preloader');

    if (form && preloader) {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            preloader.style.display = 'flex';
            setTimeout(function() {
                form.submit();
            }, 1000);
        });
    }
});