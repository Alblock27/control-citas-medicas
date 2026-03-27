// agregar_paciente.js

// ===== CORRECCIÓN PARA MODO EDICIÓN =====
function inicializarModoEdicion() {
    const editar = window.EDITAR_MODE || false;
    const paciente = window.PACIENTE_DATA || {};
    
    if (!editar || !paciente) return;
    
    console.log('🔧 Iniciando modo edición...');
    
    // 1. RESTAURAR CHECKBOXES DE TELÉFONO
    const tieneTelMovil = document.getElementById('tieneTelMovil');
    const tieneTelCasa = document.getElementById('tieneTelCasa');
    const telefonoMovilGroup = document.getElementById('telefonoMovilGroup');
    const telefonoCasaGroup = document.getElementById('telefonoCasaGroup');
    
    // Verificar si tiene teléfono móvil guardado
    if (paciente.telefono_movil) {
        if (tieneTelMovil) {
            console.log('✅ Marcando checkbox teléfono móvil');
            tieneTelMovil.checked = true;
            if (telefonoMovilGroup) {
                telefonoMovilGroup.classList.remove('d-none');
            }
        }
    }
    
    // Verificar si tiene teléfono de casa guardado
    if (paciente.telefono_casa) {
        if (tieneTelCasa) {
            console.log('✅ Marcando checkbox teléfono casa');
            tieneTelCasa.checked = true;
            if (telefonoCasaGroup) {
                telefonoCasaGroup.classList.remove('d-none');
            }
        }
    }
    
    // 2. ESTABLECER VALORES DE LOS CÓDIGOS DE TELÉFONO
    const codTelef = document.getElementById('cod_telef');
    const codTelefCasa = document.getElementById('cod_telef_casa');
    
    if (paciente.cod_telef && codTelef) {
        codTelef.value = paciente.cod_telef;
        console.log('📞 Código móvil restaurado:', paciente.cod_telef);
    }
    
    if (paciente.cod_telef_casa && codTelefCasa) {
        codTelefCasa.value = paciente.cod_telef_casa;
        console.log('🏠 Código casa restaurado:', paciente.cod_telef_casa);
    }
    
    // 3. ESTABLECER VALORES DE LOS NÚMEROS DE TELÉFONO
    const telefonoMovilInput = document.querySelector('[name="telefono_movil"]');
    const telefonoCasaInput = document.getElementById('telefono_casa');
    
    if (paciente.telefono_movil && telefonoMovilInput) {
        telefonoMovilInput.value = paciente.telefono_movil;
        console.log('📱 Teléfono móvil restaurado:', paciente.telefono_movil);
    }
    
    if (paciente.telefono_casa && telefonoCasaInput) {
        telefonoCasaInput.value = paciente.telefono_casa;
        console.log('🏠 Teléfono casa restaurado:', paciente.telefono_casa);
    }
    
    // 4. RESTAURAR FECHA DE NACIMIENTO (asegurar formato correcto)
    const fNacInput = document.querySelector('[name="f_nac"]');
    if (paciente.f_nac && fNacInput) {
        fNacInput.value = paciente.f_nac;
        console.log('📅 Fecha de nacimiento restaurada:', paciente.f_nac);
        
        // Recalcular edad con la fecha restaurada
        calcularEdad(fNacInput.value);
    }
    
    // 5. HABILITAR BOTÓN DE GUARDAR (revalidar campos)
    setTimeout(function() {
        validarTodosLosCampos();
        console.log('✅ Validación inicial completada en modo edición');
    }, 500);
    
    console.log('✅ Modo edición configurado correctamente');
}

function calcularEdad(fechaNac) {
    if (!fechaNac) return;
    const hoy = new Date();
    const nacimiento = new Date(fechaNac);
    let edad = hoy.getFullYear() - nacimiento.getFullYear();
    const m = hoy.getMonth() - nacimiento.getMonth();
    if (m < 0 || (m === 0 && hoy.getDate() < nacimiento.getDate())) {
        edad--;
    }
    
    const edadInput = document.getElementById('edadInput');
    const fNacInput = document.querySelector('[name="f_nac"]');
    const submitBtn = document.getElementById('submitBtn');
    
    if (edad < 5) {
        edadInput.value = edad > 0 ? edad : '';
        
        // Mostrar error
        let errorDiv = fNacInput.parentElement.querySelector('.form-error-edad');
        if (!errorDiv) {
            errorDiv = document.createElement('div');
            errorDiv.className = 'form-error form-error-edad text-danger mt-1';
            fNacInput.parentElement.appendChild(errorDiv);
        }
        errorDiv.textContent = 'El paciente debe tener al menos 5 años de edad.';
        
        // Deshabilitar botón
        submitBtn.disabled = true;
    } else {
        edadInput.value = edad > 0 ? edad : '';
        
        // Remover error si existe
        const errorDiv = fNacInput.parentElement.querySelector('.form-error-edad');
        if (errorDiv) {
            errorDiv.remove();
        }
    }
    document.getElementById('edadInput').value = edad > 0 ? edad : '';
}

function validarExistencia(input, field) {
    const minLength = field === 'cedula' ? 7 : input.maxLength;
    if (input.value.length >= minLength) {
        fetch(`/validar_paciente/?${field}=${input.value}`)
            .then(response => response.json())
            .then(data => {
                let error = input.parentElement.querySelector('.form-error');
                if (data.exists) {
                    if (!error) {
                        error = document.createElement('div');
                        error.className = 'form-error text-danger mt-1';
                        input.parentElement.appendChild(error);
                    }
                    error.textContent = `Ya existe un paciente con esta ${field === 'cedula' ? 'cédula' : 'teléfono móvil'}.`;
                    document.getElementById('submitBtn').disabled = true;
                } else {
                    if (error) error.remove();
                    validarTodosLosCampos();
                }
            });
    }
}

const campos = {
    cedula: {
        required: true,
        validate: v => /^\d{7,10}$/.test(v),
        msg: 'La cédula debe tener entre 7 y 10 dígitos.'
    },
    nombre_p: {
        required: true,
        validate: v => /^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+$/.test(v),
        msg: 'El nombre solo puede contener letras y espacios.'
    },
    apellido_p: {
        required: true,
        validate: v => /^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+$/.test(v),
        msg: 'El apellido solo puede contener letras y espacios.'
    },
    sexo: {
        required: true,
        validate: v => v !== "" && v !== null,
        msg: 'Debe seleccionar el sexo del paciente.'
    },
    direccion: {
        required: true,
        validate: v => v.length >= 5,
        msg: 'La dirección debe tener al menos 5 caracteres.'
    },
    telefono_movil: {
        required: false,
        validate: v => /^\d{7}$/.test(v),
        msg: 'El teléfono debe tener exactamente 7 dígitos.'
    },
    telefono_casa: {
        required: false,
        validate: v => /^\d{7}$/.test(v),
        msg: 'El teléfono de casa debe tener exactamente 7 dígitos.'
    },
    f_nac: {
        required: true,
        validate: v => !!v,
        msg: 'La fecha de nacimiento es obligatoria.'
    }
};

const etiquetas = {
    cedula: "Cédula",
    nombre_p: "Nombre",
    apellido_p: "Apellido",
    sexo: "Sexo",
    direccion: "Dirección",
    telefono_movil: "Teléfono móvil",
    telefono_casa: "Teléfono de casa",
    f_nac: "Fecha de nacimiento"
};

function actualizarVisibilidadTelefono() {
    const tieneTelMovil = document.getElementById('tieneTelMovil');
    const tieneTelCasa = document.getElementById('tieneTelCasa');
    const telefonoMovilGroup = document.getElementById('telefonoMovilGroup');
    const telefonoCasaGroup = document.getElementById('telefonoCasaGroup');
    const telefonoInput = document.querySelector('[name=telefono_movil]');
    const telefonoCasaInput = document.getElementById('telefono_casa');
    const codTelef = document.getElementById('cod_telef');
    const codTelefCasa = document.getElementById('cod_telef_casa');
    
    if (tieneTelMovil && tieneTelMovil.checked) {
        telefonoMovilGroup.classList.remove('d-none');
        campos.telefono_movil.required = true;
    } else {
        telefonoMovilGroup.classList.add('d-none');
        campos.telefono_movil.required = false;
        if (telefonoInput) telefonoInput.value = '';
        if (codTelef) codTelef.value = '';
    }

    if (tieneTelCasa && tieneTelCasa.checked) {
        telefonoCasaGroup.classList.remove('d-none');
        campos.telefono_casa.required = true;
    } else {
        telefonoCasaGroup.classList.add('d-none');
        campos.telefono_casa.required = false;
        if (telefonoCasaInput) telefonoCasaInput.value = '';
        if (codTelefCasa) codTelefCasa.value = '';
    }

    validarTodosLosCampos();
}

function validarCampo(input) {
    const name = input.name || input.id;
    if (!campos[name]) return true;
    const etiqueta = etiquetas[name] || name;
    const value = input.value.trim();
    let valido = true;
    let msg = '';

    if (campos[name].required && !value) {
        valido = false;
        msg = `${etiqueta}: Este campo es obligatorio.`;
    } else if (value && !campos[name].validate(value)) {
        valido = false;
        msg = `${etiqueta}: ${campos[name].msg}`;
    }

    let error = input.parentElement.querySelector('.form-error');
    if (!valido) {
        if (!error) {
            error = document.createElement('div');
            error.className = 'form-error text-danger mt-1';
            input.parentElement.appendChild(error);
        }
        error.textContent = msg;
    } else if (error) {
        error.remove();
    }
    return valido;
}

function validarTodosLosCampos() {
    const form = document.querySelector('form');
    const submitBtn = document.getElementById('submitBtn');
    let todosValidos = true;
    
    Object.keys(campos).forEach(name => {
        const input = form.querySelector(`[name=${name}]`) || document.getElementById(name);
        if (input) {
            if (!validarCampo(input)) {
                todosValidos = false;
            }
        }
    });
    submitBtn.disabled = !todosValidos;
}

// Inicialización
document.addEventListener('DOMContentLoaded', function() {
    const form = document.querySelector('form');
    const submitBtn = document.getElementById('submitBtn');
    const cedulaInput = form.querySelector('[name=cedula]');
    const telefonoInput = form.querySelector('[name=telefono_movil]');
    const telefonoCasaInput = document.getElementById('telefono_casa');
    const tieneTelMovil = document.getElementById('tieneTelMovil');
    const tieneTelCasa = document.getElementById('tieneTelCasa');
    const codTelef = document.getElementById('cod_telef');
    const codTelefCasa = document.getElementById('cod_telef_casa');
    const nombreInput = form.querySelector('[name="nombre_p"]');
    const apellidoInput = form.querySelector('[name="apellido_p"]');
    const nombreFilterRegex = /[^a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s'\-]/g;
    const fNacInput = document.querySelector('[name="f_nac"]');

    // Cédula ahora acepta hasta 10 dígitos
    if (cedulaInput) {
        cedulaInput.setAttribute('maxlength', '10');
        cedulaInput.addEventListener('input', function() {
            this.value = this.value.replace(/[^0-9]/g, '');
            if (this.value.length > 10) this.value = this.value.slice(0, 10);
            validarExistencia(this, 'cedula');
            validarCampo(this);
            validarTodosLosCampos();
        });
    }

    if (telefonoInput) {
        telefonoInput.setAttribute('maxlength', '7');
        telefonoInput.addEventListener('input', function() {
            this.value = this.value.replace(/[^0-9]/g, '');
            if (this.value.length > 7) this.value = this.value.slice(0, 7);
            validarExistencia(this, 'telefono_movil');
            validarCampo(this);
            validarTodosLosCampos();
        });
    }

    if (telefonoCasaInput) {
        telefonoCasaInput.addEventListener('input', function() {
            this.value = this.value.replace(/[^0-9]/g, '');
            if (this.value.length > 7) this.value = this.value.slice(0, 7);
            validarCampo(this);
            validarTodosLosCampos();
        });
    }

    if (nombreInput) {
        nombreInput.addEventListener('input', function() {
            this.value = this.value.replace(nombreFilterRegex, '');
            validarCampo(this);
            validarTodosLosCampos();
        });
    }

    if (apellidoInput) {
        apellidoInput.addEventListener('input', function() {
            this.value = this.value.replace(nombreFilterRegex, '');
            validarCampo(this);
            validarTodosLosCampos();
        });
    }

    if (tieneTelMovil) tieneTelMovil.addEventListener('change', actualizarVisibilidadTelefono);
    if (tieneTelCasa) tieneTelCasa.addEventListener('change', actualizarVisibilidadTelefono);
    actualizarVisibilidadTelefono();

    // Manejo correcto del envío
    form.addEventListener('submit', function(e) {
        // Si tiene móvil, validar que tenga código
        if (tieneTelMovil && tieneTelMovil.checked) {
            if (!codTelef.value) {
                e.preventDefault();
                Swal.fire({
                    icon: 'warning',
                    title: 'Código requerido',
                    text: 'Por favor seleccione el código de móvil'
                });
                return false;
            }
            if (!telefonoInput.value || telefonoInput.value.length !== 7) {
                e.preventDefault();
                Swal.fire({
                    icon: 'warning',
                    title: 'Teléfono inválido',
                    text: 'El teléfono móvil debe tener exactamente 7 dígitos'
                });
                return false;
            }
        }
        
        // Si solo tiene casa, copiar a móvil
        if ((tieneTelCasa && tieneTelCasa.checked) && !(tieneTelMovil && tieneTelMovil.checked)) {
            if (!codTelefCasa.value) {
                e.preventDefault();
                Swal.fire({
                    icon: 'warning',
                    title: 'Código requerido',
                    text: 'Por favor seleccione el código de teléfono de casa'
                });
                return false;
            }
            if (!telefonoCasaInput.value || telefonoCasaInput.value.length !== 7) {
                e.preventDefault();
                Swal.fire({
                    icon: 'warning',
                    title: 'Teléfono inválido',
                    text: 'El teléfono de casa debe tener exactamente 7 dígitos'
                });
                return false;
            }
            // Copiar valores de casa a móvil
            if (telefonoInput) telefonoInput.value = telefonoCasaInput.value;
            if (codTelef) codTelef.value = codTelefCasa.value;
        }
        
        return true;
    });
    const sexoInput = form.querySelector('[name="sexo"]');
const direccionInput = form.querySelector('[name="direccion"]');

if (sexoInput) {
    sexoInput.addEventListener('change', function() {
        validarCampo(this);
        validarTodosLosCampos();
    });
}

if (direccionInput) {
    direccionInput.addEventListener('input', function() {
        validarCampo(this);
        validarTodosLosCampos();
    });
}

    Object.keys(campos).forEach(name => {
        const input = form.querySelector(`[name=${name}]`) || document.getElementById(name);
        if (input) {
            input.addEventListener('input', function() {
                validarCampo(input);
                validarTodosLosCampos();
            });
        }
    });

    // Calcular edad
    if (fNacInput) {
        calcularEdad(fNacInput.value);
        fNacInput.addEventListener('change', function() {
            calcularEdad(this.value);
        });
    }

    // Inicializar modo edición si aplica
    inicializarModoEdicion();
    
    validarTodosLosCampos();
});

