// agregar_consulta.js

document.addEventListener('DOMContentLoaded', function() {
    // ========================================
    // VARIABLES GLOBALES Y ELEMENTOS DEL DOM
    // ========================================
    const patologiasSeleccionadas = new Set();
    let timeoutBusqueda = null;
    const esEdicion = window.EDITAR_MODE || false;

    const buscadorInput = document.getElementById('buscar_patologia');
    const checklistContainer = document.getElementById('patologias_checklist');
    const seleccionadasContainer = document.getElementById('patologias_seleccionadas_container');
    const tagsContainer = document.getElementById('patologias_seleccionadas_tags');
    const form = document.getElementById('consultaForm');

    // Elementos del Modal de Patología Personalizada
    const modalPersonalizada = document.getElementById('modalPatologiaPersonalizada');
    const formNuevaPatologia = document.getElementById('formNuevaPatologia');
    const btnGuardarPatologia = document.getElementById('btnGuardarPatologia');
    const errorDisplay = document.getElementById('patologia-error-message');
    const codigoInput = document.getElementById('codigoPatologia');
    const nombreInput = document.getElementById('nombrePatologia');

    // Elemento del select de cita
    const citaSelect = document.getElementById('cita_select');

    // ========================================
    // CARGAR PATOLOGÍAS PREVIAS (MODO EDICIÓN)
    // ========================================
    if (window.PATOLOGIAS_PREVIAS && window.PATOLOGIAS_PREVIAS.length > 0) {
        window.PATOLOGIAS_PREVIAS.forEach(function(codigo) {
            if (codigo) {
                patologiasSeleccionadas.add(codigo);
            }
        });
        actualizarTagsSeleccionadas();
    }

    // ========================================
    // FUNCIONES DE PATOLOGÍAS
    // ========================================
    
    function buscarPatologias(query) {
        const url = (window.API_BUSCAR_PATOLOGIAS_URL || '/api/buscar_patologias/') + "?q=" + encodeURIComponent(query);
        
        fetch(url)
            .then(response => response.json())
            .then(data => {
                mostrarPatologias(data.resultados);
            })
            .catch(error => {
                console.error('Error al buscar patologías:', error);
                checklistContainer.innerHTML = '<div class="text-danger text-center p-3">Error al cargar patologías</div>';
            });
    }

    function mostrarPatologias(patologias) {
        if (patologias.length === 0) {
            checklistContainer.innerHTML = '<div class="text-center text-muted p-3">No se encontraron patologías</div>';
            return;
        }

        checklistContainer.innerHTML = '';
        
        patologias.forEach(patologia => {
            const patologiaCodigo = patologia.id || patologia.codigo; 
            const isChecked = patologiasSeleccionadas.has(patologiaCodigo);
            const cleanId = `pat_${patologiaCodigo.replace(/[^a-zA-Z0-9]/g, '_')}`;
            
            const item = document.createElement('div');
            item.className = 'patologia-checkbox-item';
            item.innerHTML = `
                <div class="custom-control custom-checkbox">
                    <input 
                        type="checkbox" 
                        class="custom-control-input" 
                        id="${cleanId}" 
                        value="${patologiaCodigo}"
                        data-nombre="${patologia.nombre}"
                        ${isChecked ? 'checked' : ''}
                    />
                    <label class="custom-control-label" for="${cleanId}">
                        <strong>${patologia.codigo}</strong> - ${patologia.nombre}
                    </label>
                </div>
            `;
            
            const checkbox = item.querySelector('input[type="checkbox"]');
            checkbox.addEventListener('change', function() {
                if (this.checked) {
                    agregarPatologia(this.value, this.dataset.nombre);
                } else {
                    quitarPatologia(this.value);
                }
            });
            
            checklistContainer.appendChild(item);
        });
    }

    function agregarPatologia(codigo, nombre) {
        patologiasSeleccionadas.add(codigo);
        actualizarTagsSeleccionadas();
        
        const checkbox = document.querySelector(`input[value="${codigo}"]`);
        if (checkbox) {
            checkbox.checked = true;
        }
    }

    function quitarPatologia(codigo) {
        patologiasSeleccionadas.delete(codigo);
        actualizarTagsSeleccionadas();
        
        const checkbox = document.querySelector(`input[value="${codigo}"]`);
        if (checkbox) {
            checkbox.checked = false;
        }
    }

    function actualizarTagsSeleccionadas() {
        if (patologiasSeleccionadas.size === 0) {
            seleccionadasContainer.style.display = 'none';
            return;
        }

        seleccionadasContainer.style.display = 'block';
        tagsContainer.innerHTML = '';

        patologiasSeleccionadas.forEach(codigo => {
            const tag = document.createElement('span');
            tag.className = 'patologia-tag';
            tag.innerHTML = `
                ${codigo}
                <span class="remove-tag" data-codigo="${codigo}">×</span>
            `;
            
            tag.querySelector('.remove-tag').addEventListener('click', function() {
                quitarPatologia(this.dataset.codigo);
            });
            
            tagsContainer.appendChild(tag);
        });
    }

    // ========================================
    // EVENT LISTENERS DE PATOLOGÍAS Y FORMULARIO
    // ========================================
    
    if (buscadorInput) {
        buscadorInput.addEventListener('input', function() {
            clearTimeout(timeoutBusqueda);
            
            const query = this.value.trim();
            
            if (query.length === 0) {
                checklistContainer.innerHTML = `
                    <div class="text-center text-muted">
                        <i class="fas fa-search fa-2x mb-2"></i>
                        <p>Escriba en el buscador para ver patologías disponibles</p>
                    </div>
                `;
                return;
            }

            timeoutBusqueda = setTimeout(() => {
                checklistContainer.innerHTML = '<div class="text-center p-3"><i class="fas fa-spinner fa-spin"></i> Buscando...</div>';
                buscarPatologias(query);
            }, 300);
        });
    }

    if (codigoInput) {
        codigoInput.addEventListener('input', function() {
            this.value = this.value.toUpperCase();
        });
    }

    if (formNuevaPatologia) {
        formNuevaPatologia.addEventListener('submit', function(e) {
            e.preventDefault();
            
            btnGuardarPatologia.disabled = true;
            errorDisplay.classList.add('d-none');
            errorDisplay.innerHTML = '';

            const formData = new FormData(formNuevaPatologia);
            const url = window.AGREGAR_PATOLOGIA_URL || '/agregar_patologia_personalizada/';
            
            fetch(url, {
                method: 'POST',
                body: formData,
                credentials: 'same-origin',
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    const codigo = data.patologia.codigo;
                    const nombre = data.patologia.nombre;
                    
                    agregarPatologia(codigo, nombre);
                    
                    $(modalPersonalizada).modal('hide');
                    formNuevaPatologia.reset();
                    
                    if (buscadorInput.value.trim().length > 0) {
                        buscarPatologias(buscadorInput.value.trim());
                    }
                } else {
                    errorDisplay.innerHTML = data.error || 'Ocurrió un error desconocido.';
                    errorDisplay.classList.remove('d-none');
                }
            })
            .catch(error => {
                console.error('Error al guardar la patología:', error);
                errorDisplay.innerHTML = 'Error de conexión. Intente de nuevo.';
                errorDisplay.classList.remove('d-none');
            })
            .finally(() => {
                btnGuardarPatologia.disabled = false;
            });
        });
    }

    if (modalPersonalizada) {
        $(modalPersonalizada).on('hidden.bs.modal', function () {
            errorDisplay.classList.add('d-none');
            errorDisplay.innerHTML = '';
            formNuevaPatologia.reset();
        });
    }

    if (form) {
        form.addEventListener('submit', function(e) {
            document.querySelectorAll('input[name="patologias_seleccionadas[]"]').forEach(el => el.remove());
            
            patologiasSeleccionadas.forEach(codigo => {
                const input = document.createElement('input');
                input.type = 'hidden';
                input.name = 'patologias_seleccionadas[]';
                input.value = codigo;
                form.appendChild(input);
            });
        });
    }

    // ========================================
    // INFORMACIÓN DEL PACIENTE
    // ========================================
    
    function clearInfo(){
        ['p_nombre','p_apellido','p_cedula','p_edad','p_sexo','p_direccion'].forEach(function(id){
            const el = document.getElementById(id); 
            if (el) el.value = '';
        });
    }

    function fetchAndFill(id){
        clearInfo();
        if (!id) return;
        
        const url = (window.API_CITA_PACIENTE_URL || '/api/cita/') + encodeURIComponent(id) + '/paciente/'; 
        
        fetch(url, {credentials: 'same-origin'})
            .then(function(res){
                if (!res.ok) throw new Error('No encontrado');
                return res.json();
            })
            .then(function(data){
                if (data && !data.error) {
                    document.getElementById('p_nombre').value = data.nombre || '';
                    document.getElementById('p_apellido').value = data.apellido || '';
                    document.getElementById('p_cedula').value = data.cedula || '';
                    document.getElementById('p_edad').value = data.edad || '';
                    document.getElementById('p_sexo').value = data.sexo || '';
                    document.getElementById('p_direccion').value = data.direccion || '';
                }
            })
            .catch(function(err){
                console.error('Error al cargar datos del paciente:', err);
                clearInfo();
            });
    }

    // Adjuntar Event Listener al select de la cita
    if (citaSelect){
        citaSelect.addEventListener('change', function(){
            fetchAndFill(this.value);
        });
        
        // Cargar datos si hay un valor inicial
        if (citaSelect.value) {
            fetchAndFill(citaSelect.value);
        }
    }

    // ========================================
    // INICIALIZAR SELECT2
    // ========================================
    
    $(document).ready(function() {
        $('.select2').select2({
            placeholder: "Seleccione una opción",
            allowClear: true
        });
        
        if (citaSelect && citaSelect.value) {
            setTimeout(function() {
                fetchAndFill(citaSelect.value);
            }, 100);
        }
    });
});