// agregar_cita.js

document.addEventListener('DOMContentLoaded', function() {
    const esEdicion = window.EDITAR_MODE || false;
    const formCita = document.getElementById('citaForm');
    const submitBtn = document.getElementById('submitBtn');
    
    // Función para habilitar/deshabilitar el botón de guardar
    function checkFormValidity() {
        const pacienteId = document.getElementById('paciente_id') ? document.getElementById('paciente_id').value : '1';
        const medicoSelect = document.getElementById('id_medico');
        const fCitaInput = document.getElementById('id_f_cita');
        const motivCInput = document.getElementById('id_motiv_c');
        
        let isValid = true;
        
        // Comprobar campos obligatorios (solo los que el usuario puede editar/seleccionar)
        if (!pacienteId && !esEdicion) {
            isValid = false;
        }
        if (!esEdicion && medicoSelect && !medicoSelect.value) {
            isValid = false;
        }
        if (fCitaInput && !fCitaInput.value) {
             isValid = false;
        }
        if (motivCInput && !motivCInput.value.trim()) {
            isValid = false;
        }

        submitBtn.disabled = !isValid;
    }

    // Si estamos en modo crear, configurar búsqueda de paciente
    if (!esEdicion) {
        const btnBuscar = document.getElementById('btnBuscarPaciente');
        const cedulaInput = document.getElementById('cedula_buscar');
        const pacienteIdInput = document.getElementById('paciente_id');
        const errorDiv = document.getElementById('buscar_cedula_error');
        
        // Escuchadores de cambio en el formulario para validar y habilitar botón
        formCita.addEventListener('input', checkFormValidity);
        
        // Buscar al presionar Enter en el input de cédula
        if (cedulaInput) {
            cedulaInput.addEventListener('keypress', function(e) {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    btnBuscar.click();
                }
            });
        }
        
        // Función para buscar paciente
        if (btnBuscar) {
            btnBuscar.addEventListener('click', function() {
                const cedula = cedulaInput.value.trim();
                errorDiv.textContent = '';
                pacienteIdInput.value = '';
                checkFormValidity();
                
                if (!cedula) {
                    errorDiv.textContent = 'Por favor ingrese una cédula para buscar.';
                    Swal.fire({
                        icon: 'warning',
                        title: 'Cédula requerida',
                        text: 'Por favor ingrese una cédula para buscar'
                    });
                    return;
                }
                
                if (cedula.length < 7 || cedula.length > 10) {
                    errorDiv.textContent = 'La cédula debe tener entre 7 y 10 dígitos.';
                    Swal.fire({
                        icon: 'warning',
                        title: 'Cédula inválida',
                        text: 'La cédula debe tener entre 7 y 10 dígitos'
                    });
                    return;
                }
                
                // Mostrar loading
                btnBuscar.disabled = true;
                btnBuscar.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Buscando...';
                
                // Buscar paciente (usar la URL correcta de tu proyecto)
                const PACIENTE_URL = window.PACIENTE_CEDULA_URL || '/paciente_por_cedula/';
                fetch(PACIENTE_URL + '?cedula=' + encodeURIComponent(cedula), { credentials: 'same-origin' })
                    .then(response => response.json())
                    .then(data => {
                        if (data.found) {
                            // Guardar el ID del paciente
                            pacienteIdInput.value = data.id;
                            checkFormValidity();

                            // Mostrar información completa en Sweet Alert
                            Swal.fire({
                                icon: 'success',
                                title: '¡Paciente encontrado!',
                                html: `
                                    <div style="text-align: left; padding: 15px;">
                                        <p style="margin: 10px 0;"><strong>Nombre:</strong> ${data.nombre} ${data.apellido}</p>
                                        <p style="margin: 10px 0;"><strong>Edad:</strong> ${data.edad} años</p>
                                        <p style="margin: 10px 0;"><strong>Sexo:</strong> ${data.sexo}</p>
                                    </div>
                                `,
                                confirmButtonText: 'Continuar',
                                confirmButtonColor: '#28a745'
                            });
                        } else {
                            pacienteIdInput.value = '';
                            checkFormValidity();
                            errorDiv.textContent = 'No se encontró ningún paciente con esa cédula.';
                            
                            const AGREGAR_PACIENTE_URL = window.AGREGAR_PACIENTE_URL || '/agregar_paciente/';
                            Swal.fire({
                                icon: 'error',
                                title: 'Paciente no encontrado',
                                text: 'No existe un paciente con esa cédula',
                                confirmButtonText: 'Registrar nuevo paciente',
                                showCancelButton: true,
                                cancelButtonText: 'Cancelar'
                            }).then((result) => {
                                if (result.isConfirmed) {
                                    window.location.href = AGREGAR_PACIENTE_URL;
                                }
                            });
                        }
                    })
                    .catch(error => {
                        console.error('Error:', error);
                        errorDiv.textContent = 'Ocurrió un error al buscar el paciente';
                        Swal.fire({
                            icon: 'error',
                            title: 'Error',
                            text: 'Ocurrió un error al buscar el paciente'
                        });
                    })
                    .finally(() => {
                        btnBuscar.disabled = false;
                        btnBuscar.innerHTML = '<i class="fas fa-search"></i> Buscar';
                    });
            });
        }
        
        // Validar que se haya seleccionado un paciente antes de enviar
        if (formCita) {
            formCita.addEventListener('submit', function(e) {
                const pacienteId = pacienteIdInput.value;
                checkFormValidity();

                if (!pacienteId) {
                    e.preventDefault();
                    Swal.fire({
                        icon: 'warning',
                        title: 'Paciente no seleccionado',
                        text: 'Debe buscar y seleccionar un paciente antes de guardar la cita'
                    });
                    return false;
                }
            });
        }
    } else {
        // MODO EDICIÓN: Solo verificar los campos editables
        formCita.addEventListener('input', checkFormValidity);
        // Llamada inicial para establecer el estado del botón
        checkFormValidity();
    }
});