// modal_emergencia.js

document.addEventListener('DOMContentLoaded', function () {
    // Variables para emergencia
    const patologiasEmergencia = new Set();
    let timeoutEmergencia = null;

    // Elementos
    const buscadorEmerg = document.getElementById('buscar_patologia_emerg');
    const listEmerg = document.getElementById('patologias_list_emerg');
    const seleccionadasEmerg = document.getElementById('patologias_seleccionadas_emerg');
    const tagsEmerg = document.getElementById('patologias_tags_emerg');

    // Elementos de teléfono
    const tieneTelMovilEmerg = document.getElementById('tieneTelMovilEmerg');
    const tieneTelCasaEmerg = document.getElementById('tieneTelCasaEmerg');
    const telefonoMovilGroupEmerg = document.getElementById('telefonoMovilGroupEmerg');
    const telefonoCasaGroupEmerg = document.getElementById('telefonoCasaGroupEmerg');
    const telefonoMovilInput = document.getElementById('telefono_movil_p');
    const telefonoCasaInput = document.getElementById('telefono_casa_emerg');
    const codTelefMovil = document.getElementById('cod_telef_p');
    const codTelefCasa = document.getElementById('cod_telef_casa_emerg');

    // Formulario y Botón
    const formEmergencia = document.getElementById('formEmergencia');
    const btnGuardar = document.getElementById('btnGuardarEmergencia');
    const errorAlert = document.getElementById('errorAlert');
    const errorList = document.getElementById('errorList');

    // Helper: usar data-required para evitar validación nativa del navegador
    function isRequired(input) {
        return input && input.dataset && input.dataset.required === 'true';
    }

    // --- LÓGICA DE VALIDACIÓN EN TIEMPO REAL ---

    const validators = {
        cedula: {
            validate: (val) => /^\d{7,10}$/.test(val),
            msg: "La cédula debe tener entre 7 y 10 dígitos numéricos."
        },
        nombre_p: {
            validate: (val) => val.trim().length >= 2 && /^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+$/.test(val),
            msg: "Ingrese un nombre válido (solo letras, mín. 2 caracteres)."
        },
        apellido_p: {
            validate: (val) => val.trim().length >= 2 && /^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+$/.test(val),
            msg: "Ingrese un apellido válido (solo letras, mín. 2 caracteres)."
        },
        direccion: {
            validate: (val) => val.trim().length >= 5,
            msg: "La dirección debe ser más detallada."
        },
        conducta_seguida: {
            validate: (val) => val.trim().length >= 5,
            msg: "Describa la conducta seguida con más detalle."
        },
        motivo: {
            validate: (val) => val.trim().length >= 5,
            msg: "Describa el motivo con más detalle."
        },
        telefono_movil_p: {
            validate: (val) => {
                 // Teléfono opcional: permitir vacío, validar si hay valor
                if (!val || val.trim() === '') return true;
                return /^\d{7}$/.test(val);
            },
            msg: "El teléfono debe tener 7 dígitos."
        },
        telefono_casa: {
            validate: (val) => {
                // Teléfono opcional: permitir vacío, validar si hay valor
                if (!val || val.trim() === '') return true;
                return /^\d{7}$/.test(val);
            },
            msg: "El teléfono debe tener 7 dígitos."
        },
        required: {
            validate: (val) => val.trim() !== "",
            msg: "Este campo es obligatorio."
        }
    };

    function showError(input, message) {
        const formGroup = input.closest('.form-group');
        let errorDiv = formGroup.querySelector('.invalid-feedback');

        if (!errorDiv) {
            errorDiv = document.createElement('div');
            errorDiv.className = 'invalid-feedback';
            formGroup.appendChild(errorDiv);
        }

        input.classList.remove('is-valid');
        input.classList.add('is-invalid');
        errorDiv.textContent = message;
        errorDiv.style.display = 'block';
    }

    function showSuccess(input) {
        const formGroup = input.closest('.form-group');
        const errorDiv = formGroup.querySelector('.invalid-feedback');

        input.classList.remove('is-invalid');
        input.classList.add('is-valid');
        if (errorDiv) {
            errorDiv.style.display = 'none';
        }
    }

    function resetValidation(input) {
        input.classList.remove('is-valid', 'is-invalid');
        const formGroup = input.closest('.form-group');
        const errorDiv = formGroup.querySelector('.invalid-feedback');
        if (errorDiv) errorDiv.style.display = 'none';
    }

    function validateInput(input) {
        // Ignorar campos ocultos o deshabilitados
        if (input.offsetParent === null || input.disabled) {
            resetValidation(input);
            return true;
        }

        const name = input.name;
        const value = input.value;
        let isValid = true;
        let msg = "";

        // Reglas específicas por nombre de campo
        if (validators[name]) {
            isValid = validators[name].validate(value);
            msg = validators[name].msg;
        }
        // Validación genérica de requeridos (usar data-required para evitar mensajes nativos)
        else if (isRequired(input)) {
            isValid = validators.required.validate(value);
            msg = validators.required.msg;
        }

        // Caso especial: Selects
        if (input.tagName === 'SELECT' && isRequired(input) && input.value === "") {
            isValid = false;
            msg = "Seleccione una opción.";
        }

        if (isValid) {
            showSuccess(input);
        } else {
            showError(input, msg);
        }
        return isValid;
    }

    function checkFormValidity() {
        const inputs = formEmergencia.querySelectorAll('input, select, textarea');
        let isFormValid = true;

        inputs.forEach(input => {
            // Verificar si el campo es visible y requerido/tiene validación
            if (input.offsetParent !== null && (isRequired(input) || validators[input.name])) {
                // Check class directly to see if it's currently marked as valid
                // Si no tiene clase, validarlo ahora
                if (!input.classList.contains('is-valid') && !input.classList.contains('is-invalid')) {
                    // Solo validar si tiene valor para no llenar de rojos al inicio, 
                    // EXCEPTO si ya se intentó enviar
                    if (input.value.trim() !== "") {
                        if (!validateInput(input)) isFormValid = false;
                    } else if (isRequired(input)) {
                        // Campo requerido vacío -> formulario invalido, pero no mostramos error visual aun si no se ha tocado
                        isFormValid = false;
                    }
                } else if (input.classList.contains('is-invalid')) {
                    isFormValid = false;
                }
            }
        });

        // Validacion cruzada de edad
        const edadVal = document.getElementById('edad').value;
        if (edadVal && parseInt(edadVal) < 5) {
            isFormValid = false;
        }

        btnGuardar.disabled = !isFormValid;
    }

    // Attach listeners
    if (formEmergencia) {
        // Convertir atributos `required` nativos en `data-required` para evitar tooltips nativos
        const nativeRequiredEls = formEmergencia.querySelectorAll('[required]');
        nativeRequiredEls.forEach(el => {
            el.dataset.required = 'true';
            el.removeAttribute('required');
        });

        const inputs = formEmergencia.querySelectorAll('input, select, textarea');
        inputs.forEach(input => {
            input.addEventListener('input', () => {
                validateInput(input);
                checkFormValidity();
            });
            input.addEventListener('change', () => {
                validateInput(input);
                checkFormValidity();
            });
            input.addEventListener('blur', () => {
                validateInput(input);
                checkFormValidity();
            });
        });

        // Check inicial (pero sin mostrar errores visuales aun)
        checkFormValidity();
    }


    // --- FIN LÓGICA VALIDACIÓN ---

    // Función para capitalizar cada palabra
    function capitalizarCadaPalabra(texto) {
        if (!texto) return texto;
        return texto
            .toLowerCase()
            .split(/\s+/)
            .map(palabra => {
                if (palabra.length === 0) return palabra;
                return palabra.charAt(0).toUpperCase() + palabra.slice(1);
            })
            .join(' ');
    }

    // Auto-capitalizar nombre y apellido mientras el usuario escribe
    const nombreInput = document.getElementById('nombre_p');
    const apellidoInput = document.getElementById('apellido_p');

    if (nombreInput) {
        nombreInput.addEventListener('blur', function() {
            if (this.value.trim()) {
                const cursorPos = this.selectionStart;
                this.value = capitalizarCadaPalabra(this.value.trim());
                // Restaurar posición del cursor
                this.setSelectionRange(cursorPos, cursorPos);
            }
        });
    }

    if (apellidoInput) {
        apellidoInput.addEventListener('blur', function() {
            if (this.value.trim()) {
                const cursorPos = this.selectionStart;
                this.value = capitalizarCadaPalabra(this.value.trim());
                // Restaurar posición del cursor
                this.setSelectionRange(cursorPos, cursorPos);
            }
        });
    }

    // Función para actualizar visibilidad de teléfonos
    function actualizarVisibilidadTelefonoEmerg() {
        if (tieneTelMovilEmerg && tieneTelMovilEmerg.checked) {
            telefonoMovilGroupEmerg.classList.remove('d-none');
            // Mostrar campo (no hacerlo obligatorio)
            if (telefonoMovilInput) {
                // mantener vacío si no hay valor
            }
        } else {
            telefonoMovilGroupEmerg.classList.add('d-none');
            // Desactivar y limpiar
            if (telefonoMovilInput) {
                telefonoMovilInput.value = '';
                resetValidation(telefonoMovilInput);
            }
            if (codTelefMovil) {
                codTelefMovil.value = '';
                resetValidation(codTelefMovil);
            }
        }

        if (tieneTelCasaEmerg && tieneTelCasaEmerg.checked) {
            telefonoCasaGroupEmerg.classList.remove('d-none');
            // Mostrar campo (no hacerlo obligatorio)
        } else {
            telefonoCasaGroupEmerg.classList.add('d-none');
            if (telefonoCasaInput) {
                telefonoCasaInput.value = '';
                resetValidation(telefonoCasaInput);
            }
            if (codTelefCasa) {
                codTelefCasa.value = '';
                resetValidation(codTelefCasa);
            }
        }
        checkFormValidity();
    }

    if (tieneTelMovilEmerg) tieneTelMovilEmerg.addEventListener('change', actualizarVisibilidadTelefonoEmerg);
    if (tieneTelCasaEmerg) tieneTelCasaEmerg.addEventListener('change', actualizarVisibilidadTelefonoEmerg);
    // Ejecutar al inicio para establecer required
    actualizarVisibilidadTelefonoEmerg();

    // Calcular edad automáticamente CON VALIDACIÓN DE EDAD MÍNIMA Y FECHA FUTURA
    const fechaNacInput = document.getElementById('f_nac');
    const edadInput = document.getElementById('edad');

    if (fechaNacInput && edadInput) {
        // Establecer fecha máxima como HOY y mínima como hace 100 años
        const today = new Date();
        const todayStr = today.toISOString().split('T')[0];
        const minDate = new Date(today.getFullYear() - 100, today.getMonth(), today.getDate());
        const minDateStr = minDate.toISOString().split('T')[0];
        fechaNacInput.setAttribute('max', todayStr);
        fechaNacInput.setAttribute('min', minDateStr);

        fechaNacInput.addEventListener('blur', function () {
            const fechaVal = this.value;
            if (!fechaVal) return;

            const fechaNac = new Date(fechaVal);
            const hoy = new Date();

            // Validar fecha futura y edad máxima (100 años)
            if (fechaNac > hoy) {
                // Limpiar valor y edad
                this.value = '';
                edadInput.value = '';

                // Mostrar error
                let errorDiv = this.parentElement.querySelector('.form-error-edad-emerg');
                if (!errorDiv) {
                    errorDiv = document.createElement('div');
                    errorDiv.className = 'form-error-edad-emerg text-danger mt-1';
                    this.parentElement.appendChild(errorDiv);
                }
                errorDiv.innerHTML = '<strong>⚠️ No se pueden seleccionar fechas futuras.</strong>';
                this.classList.add('is-invalid');
                this.classList.remove('is-valid');
                checkFormValidity();
                return;
            }

            // Validar edad máxima 100 años
            const minAllowed = new Date(hoy.getFullYear() - 100, hoy.getMonth(), hoy.getDate());
            if (fechaNac < minAllowed) {
                // Limpiar valor y edad
                this.value = '';
                edadInput.value = '';

                // Mostrar error
                let errorDiv = this.parentElement.querySelector('.form-error-edad-emerg');
                if (!errorDiv) {
                    errorDiv = document.createElement('div');
                    errorDiv.className = 'form-error-edad-emerg text-danger mt-1';
                    this.parentElement.appendChild(errorDiv);
                }
                errorDiv.innerHTML = '<strong>⚠️ La fecha indica más de 100 años — revise la fecha de nacimiento.</strong>';
                this.classList.add('is-invalid');
                this.classList.remove('is-valid');
                checkFormValidity();
                return;
            }

            let edad = hoy.getFullYear() - fechaNac.getFullYear();
            const mes = hoy.getMonth() - fechaNac.getMonth();

            if (mes < 0 || (mes === 0 && hoy.getDate() < fechaNac.getDate())) {
                edad--;
            }

            edadInput.value = edad >= 0 ? edad : '';

            // Validar edad mínima
            let errorDiv = this.parentElement.querySelector('.form-error-edad-emerg');

            if (edad < 5 && edad >= 0) {
                if (!errorDiv) {
                    errorDiv = document.createElement('div');
                    errorDiv.className = 'form-error-edad-emerg text-danger mt-1';
                    errorDiv.innerHTML = '<strong>⚠️ El paciente debe tener al menos 5 años de edad.</strong>';
                    this.parentElement.appendChild(errorDiv);
                }
                this.classList.add('is-invalid');
            } else {
                if (errorDiv) {
                    errorDiv.remove();
                }
                this.classList.remove('is-invalid');
                if (edad >= 0) this.classList.add('is-valid');
            }
            checkFormValidity();
        });

        // Agregar listener 'change' solo para calcular edad al usar el selector de calendario
        // pero sin validar destructivamente (no borra el campo)
        fechaNacInput.addEventListener('change', function () {
            const fechaVal = this.value;
            // Solo calcular edad si la fecha parece completa
            if (!fechaVal || fechaVal.length < 10) return;

            const fechaNac = new Date(fechaVal);
            const hoy = new Date();
            
            // Validar que la fecha sea válida antes de calcular
            if (isNaN(fechaNac.getTime())) return;
            
            // Solo calcular edad, sin borrar ni validar aquí
            let edad = hoy.getFullYear() - fechaNac.getFullYear();
            const mes = hoy.getMonth() - fechaNac.getMonth();

            if (mes < 0 || (mes === 0 && hoy.getDate() < fechaNac.getDate())) {
                edad--;
            }

            edadInput.value = edad >= 0 ? edad : '';
        });
    }

    // Búsqueda de patologías para emergencia
    if (buscadorEmerg) {
        buscadorEmerg.addEventListener('input', function () {
            clearTimeout(timeoutEmergencia);
            const query = this.value.trim();

            if (query.length === 0) {
                listEmerg.innerHTML = '<div class="text-center text-muted p-2"><small>Escriba para buscar patologías</small></div>';
                return;
            }

            timeoutEmergencia = setTimeout(() => {
                listEmerg.innerHTML = '<div class="text-center p-2"><i class="fas fa-spinner fa-spin"></i></div>';
                buscarPatologiasEmergencia(query);
            }, 300);
        });
    }

    function buscarPatologiasEmergencia(query) {
        const url = (window.API_BUSCAR_PATOLOGIAS_URL || '/api/buscar_patologias/') + "?q=" + encodeURIComponent(query);

        fetch(url)
            .then(response => response.json())
            .then(data => {
                mostrarPatologiasEmergencia(data.resultados);
            })
            .catch(error => {
                console.error('Error:', error);
                listEmerg.innerHTML = '<div class="text-danger text-center p-2">Error al cargar</div>';
            });
    }

    function mostrarPatologiasEmergencia(patologias) {
        if (patologias.length === 0) {
            listEmerg.innerHTML = '<div class="text-center text-muted p-2">No se encontraron patologías</div>';
            return;
        }

        listEmerg.innerHTML = '';

        patologias.forEach(patologia => {
            const isChecked = patologiasEmergencia.has(patologia.codigo);

            const item = document.createElement('div');
            item.className = 'patologia-checkbox-item-small';
            item.innerHTML = `
                <div class="custom-control custom-checkbox">
                    <input 
                        type="checkbox" 
                        class="custom-control-input" 
                        id="pat_emerg_${patologia.codigo.replace(/[^a-zA-Z0-9]/g, '_')}" 
                        value="${patologia.codigo}"
                        ${isChecked ? 'checked' : ''}
                    />
                    <label class="custom-control-label" for="pat_emerg_${patologia.codigo.replace(/[^a-zA-Z0-9]/g, '_')}">
                        <strong>${patologia.codigo}</strong>
                    </label>
                </div>
            `;

            const checkbox = item.querySelector('input[type="checkbox"]');
            checkbox.addEventListener('change', function () {
                if (this.checked) {
                    patologiasEmergencia.add(this.value);
                } else {
                    patologiasEmergencia.delete(this.value);
                }
                actualizarTagsEmergencia();
            });

            listEmerg.appendChild(item);
        });
    }

    function actualizarTagsEmergencia() {
        if (patologiasEmergencia.size === 0) {
            seleccionadasEmerg.style.display = 'none';
            return;
        }

        seleccionadasEmerg.style.display = 'block';
        tagsEmerg.innerHTML = '';

        patologiasEmergencia.forEach(codigo => {
            const tag = document.createElement('span');
            tag.className = 'patologia-tag';
            tag.innerHTML = `
                ${codigo}
                <span class="remove-tag" data-codigo="${codigo}">×</span>
            `;

            tag.querySelector('.remove-tag').addEventListener('click', function () {
                patologiasEmergencia.delete(this.dataset.codigo);
                actualizarTagsEmergencia();

                const checkbox = document.querySelector(`#pat_emerg_${this.dataset.codigo.replace(/[^a-zA-Z0-9]/g, '_')}`);
                if (checkbox) checkbox.checked = false;
            });

            tagsEmerg.appendChild(tag);
        });
    }

    // Manejo del formulario de emergencia
    if (formEmergencia) {
        formEmergencia.addEventListener('submit', function (e) {
            e.preventDefault();

            // VALIDAR TODO ANTES DE ENVIAR
            let isFormValid = true;
            const inputs = formEmergencia.querySelectorAll('input, select, textarea');
            inputs.forEach(input => {
                if (input.offsetParent !== null && (isRequired(input) || validators[input.name])) {
                    if (!validateInput(input)) isFormValid = false;
                }
            });

            // VALIDAR EDAD
            const edadVal = document.getElementById('edad').value;
            if (edadVal) {
                const edad = parseInt(edadVal);
                if (edad < 5) {
                    Swal.fire({
                        title: 'Edad no válida',
                        text: 'El paciente debe tener al menos 5 años de edad.',
                        icon: 'warning',
                        confirmButtonText: 'Entendido',
                        confirmButtonColor: '#dc3545'
                    });
                    isFormValid = false;
                } else if (edad > 100) {
                    Swal.fire({
                        title: 'Edad no válida',
                        text: 'No se permiten pacientes con más de 100 años.',
                        icon: 'warning',
                        confirmButtonText: 'Entendido',
                        confirmButtonColor: '#dc3545'
                    });
                    isFormValid = false;
                }
            }

            if (!isFormValid) {
                // Scroll al primer error y mostrar SweetAlert
                const firstError = formEmergencia.querySelector('.is-invalid');
                if (firstError) {
                    firstError.focus();
                }
                Swal.fire({
                    title: 'Errores en el formulario',
                    text: 'Por favor corrige los campos señalados y vuelve a intentar.',
                    icon: 'warning',
                    confirmButtonText: 'Entendido',
                    confirmButtonColor: '#dc3545'
                });
                return false;
            }

            // Ocultar errores previos
            errorAlert.style.display = 'none';
            errorList.innerHTML = '';

            // Deshabilitar botón
            btnGuardar.disabled = true;
            btnGuardar.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Guardando...';

            const formData = new FormData(formEmergencia);

            // Función para capitalizar cada palabra correctamente
            function capitalizarCadaPalabra(texto) {
                if (!texto) return texto;
                return texto
                    .trim()
                    .toLowerCase()
                    .split(/\s+/) // Dividir por uno o más espacios
                    .map(palabra => {
                        if (palabra.length === 0) return palabra;
                        return palabra.charAt(0).toUpperCase() + palabra.slice(1);
                    })
                    .join(' ');
            }

            // Capitalizar nombre y apellido correctamente (cada palabra con mayúscula inicial)
            const nombreOriginal = formData.get('nombre_p');
            if (nombreOriginal) {
                formData.set('nombre_p', capitalizarCadaPalabra(nombreOriginal));
            }

            const apellidoOriginal = formData.get('apellido_p');
            if (apellidoOriginal) {
                formData.set('apellido_p', capitalizarCadaPalabra(apellidoOriginal));
            }

            // Hacer optativos los campos telefónicos: eliminar del FormData los campos vacíos
            function removeIfEmpty(fd, key) {
                try {
                    const v = fd.get(key);
                    if (v === null || (typeof v === 'string' && v.trim() === '')) {
                        fd.delete(key);
                    }
                } catch (err) {
                    // no hacer nada si la clave no existe
                }
            }

            // Si el usuario no marcó móvil, remover campos relacionados
            if (!(tieneTelMovilEmerg && tieneTelMovilEmerg.checked)) {
                formData.delete('telefono_movil_p');
                formData.delete('cod_telef_p');
            } else {
                removeIfEmpty(formData, 'telefono_movil_p');
                removeIfEmpty(formData, 'cod_telef_p');
            }

            // Si el usuario no marcó casa, remover campos relacionados
            if (!(tieneTelCasaEmerg && tieneTelCasaEmerg.checked)) {
                formData.delete('telefono_casa');
                formData.delete('cod_telef_casa');
            } else {
                removeIfEmpty(formData, 'telefono_casa');
                removeIfEmpty(formData, 'cod_telef_casa');
            }

            // Si solo hay teléfono de casa y no hay móvil, copiar solo si tiene valor
            const tieneMovilEnFd = formData.has('telefono_movil_p') && formData.get('telefono_movil_p') && formData.get('telefono_movil_p').trim() !== '';
            const tieneCasaEnFd = formData.has('telefono_casa') && formData.get('telefono_casa') && formData.get('telefono_casa').trim() !== '';
            if (!tieneMovilEnFd && tieneCasaEnFd) {
                const telefonoCasa = formData.get('telefono_casa');
                const codCasa = formData.get('cod_telef_casa') || '';
                if (telefonoCasa && telefonoCasa.trim() !== '') {
                    formData.set('telefono_movil_p', telefonoCasa);
                    if (codCasa.trim() !== '') formData.set('cod_telef_p', codCasa);
                }
            }

            // Agregar patologías seleccionadas
            patologiasEmergencia.forEach(codigo => {
                formData.append('patologias_seleccionadas[]', codigo);
            });

            fetch(formEmergencia.action || window.location.href, {
                method: 'POST',
                body: formData,
                headers: {
                    'X-CSRFToken': formData.get('csrfmiddlewaretoken')
                }
            })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        $('#modalEmergencia').modal('hide');
                        Swal.fire({
                            title: '¡Registro Exitoso!',
                            text: 'El paciente de emergencia ha sido registrado correctamente.',
                            icon: 'success',
                            confirmButtonText: 'Aceptar',
                            confirmButtonColor: '#28a745',
                            timer: 1800,
                            timerProgressBar: true
                        }).then(() => {
                            window.location.href = data.redirect_url || '/listar_consultas/';
                        });
                    } else {
                        // Construir HTML con errores para SweetAlert
                        let html = '<ul style="text-align:left;">';
                        if (data.field_errors) {
                            Object.keys(data.field_errors).forEach(field => {
                                data.field_errors[field].forEach(error => {
                                    html += `<li><strong>${field}:</strong> ${error}</li>`;
                                });
                            });
                        } else if (data.error) {
                            html += `<li>${data.error}</li>`;
                        } else {
                            html += '<li>Error desconocido. Revise los datos e intente nuevamente.</li>';
                        }
                        html += '</ul>';

                        Swal.fire({
                            title: 'No se pudo registrar',
                            html: html,
                            icon: 'error',
                            confirmButtonText: 'Aceptar',
                            confirmButtonColor: '#dc3545'
                        });

                        btnGuardar.disabled = false;
                        btnGuardar.innerHTML = '<i class="fas fa-save mr-2"></i>Registrar Paciente de Emergencia';
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                    Swal.fire({
                        title: 'Error de conexión',
                        text: 'Ocurrió un error de conexión. Por favor, intente nuevamente.',
                        icon: 'error',
                        confirmButtonText: 'Aceptar',
                        confirmButtonColor: '#dc3545'
                    });
                    btnGuardar.disabled = false;
                    btnGuardar.innerHTML = '<i class="fas fa-save mr-2"></i>Registrar Paciente de Emergencia';
                });
        });
    }

    // Limpiar formulario al cerrar modal
    $('#modalEmergencia').on('hidden.bs.modal', function () {
        formEmergencia.reset();
        patologiasEmergencia.clear();
        actualizarTagsEmergencia();
        errorAlert.style.display = 'none';
        errorList.innerHTML = '';
        btnGuardar.disabled = false;
        btnGuardar.innerHTML = '<i class="fas fa-save mr-2"></i>Registrar Paciente de Emergencia';
        listEmerg.innerHTML = '<div class="text-center text-muted p-2"><small>Escriba para buscar patologías</small></div>';

        // Limpiar errores visuales
        const inputs = formEmergencia.querySelectorAll('.is-valid, .is-invalid');
        inputs.forEach(input => resetValidation(input));

        // Limpiar error de edad si existe
        const errorEdad = fechaNacInput.parentElement.querySelector('.form-error-edad-emerg');
        if (errorEdad) errorEdad.remove();

        // Limpiar checkboxes y grupos de teléfono
        if (tieneTelMovilEmerg) tieneTelMovilEmerg.checked = false;
        if (tieneTelCasaEmerg) tieneTelCasaEmerg.checked = false;
        actualizarVisibilidadTelefonoEmerg();
    });
});