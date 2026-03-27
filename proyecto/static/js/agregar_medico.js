// agregar_medico.js

document.addEventListener('DOMContentLoaded', function() {
  const form = document.querySelector('form');
  const submitBtn = document.getElementById('submitBtn');
  const telefonoInput = form.querySelector('[name=telefono_movil]');
  const codTelefInput = form.querySelector('[name=cod_telef]');
  const telMovilRadio = document.getElementById('telMovilMed');
  const telCasaRadio = document.getElementById('telCasaMed');
  const labelCodigo = document.getElementById('labelCodigo');
  const labelTelefono = document.getElementById('labelTelefono');
  
  // Opciones de código según tipo de teléfono
  const codigosMovil = [
    {value: '', text: 'Seleccione código'},
    {value: '0412', text: '0412'},
    {value: '0422', text: '0422'},
    {value: '0414', text: '0414'},
    {value: '0424', text: '0424'},
    {value: '0416', text: '0416'},
    {value: '0426', text: '0426'}
  ];
  
  const codigosCasa = [
    {value: '', text: 'Seleccione código'},
    {value: '0212', text: '0212'},
    {value: '0243', text: '0243'},
    {value: '0241', text: '0241'},
    {value: '0251', text: '0251'},
    {value: '0255', text: '0255'},
    {value: '0276', text: '0276'}
  ];
  
  function actualizarOpcionesTelefono() {
    const esMovil = telMovilRadio.checked;
    const codigos = esMovil ? codigosMovil : codigosCasa;
    
    // Actualizar labels
    labelCodigo.innerHTML = esMovil ? 'Código de Móvil <span class="text-danger">*</span>' : 'Código de Casa <span class="text-danger">*</span>';
    labelTelefono.innerHTML = esMovil ? 'Teléfono Móvil <span class="text-danger">*</span>' : 'Teléfono de Casa <span class="text-danger">*</span>';
    
    // Actualizar opciones del select
    codTelefInput.innerHTML = '';
    codigos.forEach(codigo => {
      const option = document.createElement('option');
      option.value = codigo.value;
      option.textContent = codigo.text;
      codTelefInput.appendChild(option);
    });
  }
  
  if (telMovilRadio) telMovilRadio.addEventListener('change', actualizarOpcionesTelefono);
  if (telCasaRadio) telCasaRadio.addEventListener('change', actualizarOpcionesTelefono);

  if (telefonoInput) {
    telefonoInput.setAttribute('maxlength', '7');
    telefonoInput.addEventListener('input', function() {
      this.value = this.value.replace(/[^0-9]/g, '');
      if (this.value.length > 7) {
        this.value = this.value.slice(0, 7);
      }
      validarCampo(this);
      validarForm();
    });
  }

  if (codTelefInput) {
    codTelefInput.addEventListener('change', function() {
      validarCampo(this);
      validarForm();
    });
  }

  const campos = {
    nombre_med: {
      required: true,
      validate: v => /^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+$/.test(v),
      msg: 'El nombre solo puede contener letras y espacios.'
    },
    apellido_med: {
      required: true,
      validate: v => /^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s]+$/.test(v),
      msg: 'El apellido solo puede contener letras y espacios.'
    },
    especialida: {
      required: true,
      validate: v => !!v,
      msg: 'La especialidad es obligatoria.'
    },
    cod_telef: {
      required: true,
      validate: v => !!v,
      msg: 'Debe seleccionar un código.'
    },
    telefono_movil: {
      required: true,
      validate: v => /^\d{7}$/.test(v),
      msg: 'El teléfono debe tener exactamente 7 dígitos.'
    },
    direcc_med: {
      required: true,
      validate: v => !!v,
      msg: 'La dirección es obligatoria.'
    }
  };

  function validarCampo(input) {
    const name = input.name;
    if (!campos[name]) return true;
    const value = input.value.trim();
    let valido = true;
    let msg = '';
    if (campos[name].required && !value) {
      valido = false;
      msg = 'Este campo es obligatorio.';
    } else if (!campos[name].validate(value)) {
      valido = false;
      msg = campos[name].msg;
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

  function validarForm() {
    let valido = true;
    Object.keys(campos).forEach(name => {
      const input = form.querySelector(`[name=${name}]`);
      if (input && !validarCampo(input)) valido = false;
    });
    submitBtn.disabled = !valido;
    return valido;
  }

  Object.keys(campos).forEach(name => {
    const input = form.querySelector(`[name=${name}]`);
    if (input) {
      input.addEventListener('input', function() {
        validarCampo(input);
        validarForm();
      });
      input.addEventListener('blur', function() {
        validarCampo(input);
        validarForm();
      });
    }
  });

  validarForm();
});

// ===== CORRECCIÓN PARA MODO EDICIÓN MÉDICO =====
function inicializarModoEdicionMedico() {
    const editar = window.EDITAR_MODE || false;
    const medico = window.MEDICO_DATA || {};
    
    if (!editar || !medico) return;
    
    console.log('🔧 Iniciando modo edición de médico...');
    
    const telMovilRadio = document.getElementById('telMovilMed');
    const telCasaRadio = document.getElementById('telCasaMed');
    const codTelefInput = document.getElementById('cod_telef');
    const telefonoInput = document.getElementById('telefono_movil');
    
    // 1. DETECTAR Y MARCAR EL TIPO DE TELÉFONO CORRECTO
    const codigoGuardado = medico.cod_telef || '';
    const telefonoGuardado = medico.telefono_movil || '';
    
    console.log('📞 Código guardado:', codigoGuardado);
    console.log('📱 Teléfono guardado:', telefonoGuardado);
    
    // Códigos de móvil y casa para detección
    const codigosMovil = ['0412', '0422', '0414', '0424', '0416', '0426'];
    const codigosCasa = ['0212', '0243', '0241', '0251', '0255', '0276'];
    
    // Determinar tipo de teléfono
    let tipoDetectado = 'movil';  // Por defecto
    
    if (codigoGuardado) {
        if (codigosMovil.includes(codigoGuardado)) {
            tipoDetectado = 'movil';
        } else if (codigosCasa.includes(codigoGuardado)) {
            tipoDetectado = 'casa';
        }
    }
    
    console.log('🔍 Tipo detectado:', tipoDetectado);
    
    // 2. MARCAR EL RADIO BUTTON CORRECTO
    if (tipoDetectado === 'movil' && telMovilRadio) {
        telMovilRadio.checked = true;
        console.log('✅ Radio móvil marcado');
    } else if (tipoDetectado === 'casa' && telCasaRadio) {
        telCasaRadio.checked = true;
        console.log('✅ Radio casa marcado');
    }
    
    // 3. ACTUALIZAR LAS OPCIONES DEL SELECT SEGÚN EL TIPO
    function cargarOpcionesTelefono(tipo) {
        const opciones = tipo === 'movil' ? [
            {value: '', text: 'Seleccione código'},
            {value: '0412', text: '0412'},
            {value: '0422', text: '0422'},
            {value: '0414', text: '0414'},
            {value: '0424', text: '0424'},
            {value: '0416', text: '0416'},
            {value: '0426', text: '0426'}
        ] : [
            {value: '', text: 'Seleccione código'},
            {value: '0212', text: '0212'},
            {value: '0243', text: '0243'},
            {value: '0241', text: '0241'},
            {value: '0251', text: '0251'},
            {value: '0255', text: '0255'},
            {value: '0276', text: '0276'}
        ];
        
        if (codTelefInput) {
            codTelefInput.innerHTML = '';
            opciones.forEach(opt => {
                const option = document.createElement('option');
                option.value = opt.value;
                option.textContent = opt.text;
                codTelefInput.appendChild(option);
            });
            
            // Establecer el valor guardado
            if (codigoGuardado) {
                codTelefInput.value = codigoGuardado;
                console.log('📞 Código seleccionado:', codigoGuardado);
            }
        }
        
        // Actualizar labels
        const labelCodigo = document.getElementById('labelCodigo');
        const labelTelefono = document.getElementById('labelTelefono');
        
        if (labelCodigo) {
            labelCodigo.innerHTML = tipo === 'movil' 
                ? 'Código de Móvil <span class="text-danger">*</span>' 
                : 'Código de Casa <span class="text-danger">*</span>';
        }
        
        if (labelTelefono) {
            labelTelefono.innerHTML = tipo === 'movil' 
                ? 'Teléfono Móvil <span class="text-danger">*</span>' 
                : 'Teléfono de Casa <span class="text-danger">*</span>';
        }
    }
    
    // Cargar opciones según el tipo detectado
    cargarOpcionesTelefono(tipoDetectado);
    
    // 4. RESTAURAR EL NÚMERO DE TELÉFONO
    if (telefonoInput && telefonoGuardado) {
        telefonoInput.value = telefonoGuardado;
        console.log('📱 Número restaurado:', telefonoGuardado);
    }
    
    // 5. ESCUCHAR CAMBIOS EN LOS RADIO BUTTONS
    if (telMovilRadio) {
        telMovilRadio.addEventListener('change', function() {
            if (this.checked) {
                console.log('🔄 Cambiando a móvil');
                cargarOpcionesTelefono('movil');
            }
        });
    }
    
    if (telCasaRadio) {
        telCasaRadio.addEventListener('change', function() {
            if (this.checked) {
                console.log('🔄 Cambiando a casa');
                cargarOpcionesTelefono('casa');
            }
        });
    }
    
    // 6. VALIDAR CAMPOS Y HABILITAR BOTÓN
    setTimeout(function() {
        const submitBtn = document.getElementById('submitBtn');
        if (submitBtn) {
            submitBtn.disabled = false;
            console.log('✅ Botón habilitado');
        }
    }, 300);
    
    console.log('✅ Modo edición de médico configurado correctamente');
}

// Llamar a la función de modo edición después del DOMContentLoaded principal
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', inicializarModoEdicionMedico);
} else {
    inicializarModoEdicionMedico();
}