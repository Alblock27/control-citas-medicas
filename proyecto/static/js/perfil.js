// perfil.js - IGUAL QUE AGREGAR_PACIENTE.JS

document.addEventListener('DOMContentLoaded', function() {
    const form = document.querySelector('form');
    
    // 1. ELIMINAR OBLIGATORIEDAD
    if (form) {
        form.setAttribute('novalidate', true);
        const inputs = form.querySelectorAll('input, select');
        inputs.forEach(input => {
            input.removeAttribute('required');
        });
    }

    // Referencias a elementos
    const tieneTelMovil = document.getElementById('tieneTelMovil');
    const tieneTelCasa = document.getElementById('tieneTelCasa');
    const telefonoMovilGroup = document.getElementById('telefonoMovilGroup');
    const telefonoCasaGroup = document.getElementById('telefonoCasaGroup');
    // Soporta plantillas que usan 'id_cod_telef_p' o 'cod_telef_movil_p'
    const codTelefMovil = document.getElementById('id_cod_telef_p') || document.getElementById('cod_telef_movil_p');
    const codTelefCasa = document.getElementById('id_cod_telef_casa_p') || document.getElementById('cod_telef_casa_p');
    const telMovilInput = document.querySelector('#id_telefono_movil_p');
    const telCasaInput = document.querySelector('#id_telefono_casa_p');

    // --- FILTROS DE ENTRADA ---
    const regexSoloLetras = /[^a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]/g;

    ['#id_name', '#id_last_name'].forEach(selector => {
        const input = document.querySelector(selector);
        if (input) {
            input.addEventListener('input', function() {
                this.value = this.value.replace(regexSoloLetras, '');
            });
        }
    });

    // Filtros para teléfonos (solo 7 dígitos)
    if (telMovilInput) {
        telMovilInput.addEventListener('input', function() {
            this.value = this.value.replace(/\D/g, '').slice(0, 7);
        });
    }

    if (telCasaInput) {
        telCasaInput.addEventListener('input', function() {
            this.value = this.value.replace(/\D/g, '').slice(0, 7);
        });
    }

    // Email opcional
    const emailInput = document.querySelector('#id_email');
    if (emailInput) {
        emailInput.addEventListener('input', function() {
            this.removeAttribute('required');
        });
    }

    // --- FUNCIÓN PARA ACTUALIZAR VISIBILIDAD DE TELÉFONOS ---
    function actualizarVisibilidadTelefono() {
        // Mostrar/ocultar grupo móvil
        if (tieneTelMovil && tieneTelMovil.checked) {
            telefonoMovilGroup.classList.remove('d-none');
        } else {
            telefonoMovilGroup.classList.add('d-none');
            if (codTelefMovil) codTelefMovil.value = '';
            if (telMovilInput) telMovilInput.value = '';
        }

        // Mostrar/ocultar grupo casa
        if (tieneTelCasa && tieneTelCasa.checked) {
            telefonoCasaGroup.classList.remove('d-none');
        } else {
            telefonoCasaGroup.classList.add('d-none');
            if (codTelefCasa) codTelefCasa.value = '';
            if (telCasaInput) telCasaInput.value = '';
        }
    }

    // Event listeners para checkboxes
    if (tieneTelMovil) {
        tieneTelMovil.addEventListener('change', actualizarVisibilidadTelefono);
    }
    if (tieneTelCasa) {
        tieneTelCasa.addEventListener('change', actualizarVisibilidadTelefono);
    }

    // --- INICIALIZAR CON DATOS EXISTENTES ---
    function inicializarDatosUsuario() {
        if (typeof window.USUARIO_DATA !== 'undefined') {
            const datos = window.USUARIO_DATA;
            
            // Detectar si tiene teléfono móvil
            if (datos.telefono_movil_p && datos.telefono_movil_p.trim() !== '') {
                if (tieneTelMovil) {
                    tieneTelMovil.checked = true;
                }
                if (codTelefMovil && (datos.cod_telef_p || datos.cod_telef_movil_p)) {
                    try { codTelefMovil.value = datos.cod_telef_p || datos.cod_telef_movil_p; } catch(e) {}
                }
                if (telMovilInput) {
                    telMovilInput.value = datos.telefono_movil_p;
                }
            }

            // Detectar si tiene teléfono de casa
            if ((datos.telefono_casa_p && datos.telefono_casa_p.trim() !== '') || (datos.telefono_casa && datos.telefono_casa.trim() !== '')) {
                if (tieneTelCasa) {
                    tieneTelCasa.checked = true;
                }
                if (codTelefCasa && (datos.cod_telef_casa_p || datos.cod_telef_casa)) {
                    try { codTelefCasa.value = datos.cod_telef_casa_p || datos.cod_telef_casa; } catch(e) {}
                }
                if (telCasaInput) {
                    telCasaInput.value = datos.telefono_casa_p || datos.telefono_casa || '';
                }
            }

            // Actualizar visibilidad inicial
            actualizarVisibilidadTelefono();
        }
    }

    // Ejecutar inicialización
    inicializarDatosUsuario();

    // --- MANEJO DE ENVÍO ---
    if (form) {
        form.addEventListener('submit', function(e) {
            e.preventDefault();

            let errores = [];
            
            // Validar teléfono móvil solo si está marcado
            if (tieneTelMovil && tieneTelMovil.checked) {
                const movilCodigoVal = codTelefMovil ? codTelefMovil.value : '';
                if (!movilCodigoVal) {
                    errores.push('Código de móvil: Debe seleccionar un código.');
                }
                if (telMovilInput && telMovilInput.value && telMovilInput.value.length !== 7) {
                    errores.push('Teléfono móvil: Debe tener exactamente 7 dígitos.');
                }
            }

            // Validar teléfono de casa solo si está marcado
            if (tieneTelCasa && tieneTelCasa.checked) {
                const casaCodigoVal = codTelefCasa ? codTelefCasa.value : '';
                if (!casaCodigoVal) {
                    errores.push('Código de casa: Debe seleccionar un código.');
                }
                if (telCasaInput && telCasaInput.value && telCasaInput.value.length !== 7) {
                    errores.push('Teléfono de casa: Debe tener exactamente 7 dígitos.');
                }
            }

            // Validar email solo si tiene valor
            if (emailInput && emailInput.value) {
                const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
                if (!emailRegex.test(emailInput.value)) {
                    errores.push('Email: Formato de correo inválido.');
                }
            }

            // Si hay errores, mostrarlos
            if (errores.length > 0) {
                Swal.fire({
                    icon: 'error',
                    title: 'Errores en el formulario',
                    html: errores.join('<br>'),
                    confirmButtonColor: '#3085d6'
                });
                return;
            }

            // Si todo está bien, preguntar confirmación y enviar si confirma
            Swal.fire({
                title: '¿Deseas guardar los cambios?',
                icon: 'question',
                showCancelButton: true,
                confirmButtonColor: '#3085d6',
                cancelButtonColor: '#6e7881',
                confirmButtonText: 'Guardar',
                cancelButtonText: 'Seguir editando',
                reverseButtons: true
            }).then((result) => {
                if (result.isConfirmed) {
                    form.submit();
                } else {
                    Swal.fire({
                        toast: true,
                        position: 'top-end',
                        icon: 'info',
                        title: 'Puedes continuar editando',
                        showConfirmButton: false,
                        timer: 2000
                    });
                }
            });
        });
    }
});