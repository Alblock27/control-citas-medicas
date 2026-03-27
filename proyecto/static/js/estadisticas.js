// estadisticas.js (Pacientes Atendidos) - CORREGIDO FINAL

let barChart = null;
let currentFilter = 'year';
const API_URL = '/api_pacientes_atendidos_data/';

let ageMinInput, ageMaxInput, genderSelect;

document.addEventListener('DOMContentLoaded', () => {
    ageMinInput = document.getElementById('ageMin');
    ageMaxInput = document.getElementById('ageMax');
    genderSelect = document.getElementById('genderSelect');

    initEventListeners();
    loadData();
});

function initEventListeners() {
    const toggle = document.getElementById('toggleFilters');
    if (toggle) toggle.addEventListener('click', toggleFilters);

    // Listener para botones ocultos (mantener compatibilidad)
    document.querySelectorAll('.filter-btn').forEach(button => {
        button.addEventListener('click', function() {
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            currentFilter = this.dataset.filter || 'year';
            
            // Sincronizar el selector visible
            const periodoFilter = document.getElementById('periodoFilter');
            if (periodoFilter) periodoFilter.value = currentFilter;
            
            const customDates = document.getElementById('customDateInputs');
            if (currentFilter === 'custom') {
                customDates?.classList.remove('hidden');
            } else {
                customDates?.classList.add('hidden');
                loadData();
            }
        });
    });

    // Listener para el selector visible
    const periodoFilter = document.getElementById('periodoFilter');
    if (periodoFilter) {
        periodoFilter.addEventListener('change', function() {
            currentFilter = this.value;
            
            // Sincronizar botones ocultos
            document.querySelectorAll('.filter-btn').forEach(btn => {
                btn.classList.remove('active');
                if (btn.dataset.filter === currentFilter) {
                    btn.classList.add('active');
                }
            });
            
            const customDates = document.getElementById('customDateInputs');
            if (currentFilter === 'custom') {
                customDates?.classList.remove('hidden');
            } else {
                customDates?.classList.add('hidden');
                loadData();
            }
        });
    }

    const sd = document.getElementById('startDate');
    const ed = document.getElementById('endDate');
    if (sd) sd.addEventListener('change', () => { if (currentFilter === 'custom' && ed?.value) loadData(); });
    if (ed) ed.addEventListener('change', () => { if (currentFilter === 'custom' && sd?.value) loadData(); });

    if (ageMinInput) ageMinInput.addEventListener('change', loadData);
    if (ageMaxInput) ageMaxInput.addEventListener('change', loadData);
    if (genderSelect) genderSelect.addEventListener('change', loadData);

    const btnReporte = document.getElementById('btnReporteRango');
    if (btnReporte) btnReporte.addEventListener('click', () => {
        if (currentFilter === 'custom') {
            const start = document.getElementById('startDate').value;
            const end = document.getElementById('endDate').value;
            if (start && end) {
                let url = `/reporte_pacientes_atendidos_rango/?start_date=${start}&end_date=${end}`;
                const gv = genderSelect?.value; if (gv) url += `&gender=${encodeURIComponent(gv)}`;
                const amin = ageMinInput?.value; if (amin) url += `&age_min=${amin}`;
                const amax = ageMaxInput?.value; if (amax) url += `&age_max=${amax}`;
                window.open(url, '_blank');
            } else alert('Por favor, seleccione primero un rango de fechas personalizado en los filtros.');
        } else alert('Por favor, active el filtro "Personalizado" y seleccione un rango de fechas.');
    });

    const btnMor = document.getElementById('btnReporteMorbilidadRango');
    if (btnMor) btnMor.addEventListener('click', () => {
        if (currentFilter === 'custom') {
            const start = document.getElementById('startDate').value;
            const end = document.getElementById('endDate').value;
            if (start && end) {
                let url = `/reporte_morbilidad_rango/?start_date=${start}&end_date=${end}`;
                const gv = genderSelect?.value; if (gv) url += `&gender=${encodeURIComponent(gv)}`;
                const amin = ageMinInput?.value; if (amin) url += `&age_min=${amin}`;
                const amax = ageMaxInput?.value; if (amax) url += `&age_max=${amax}`;
                window.open(url, '_blank');
            } else alert('Por favor, seleccione primero un rango de fechas personalizado en los filtros.');
        } else alert('Por favor, active el filtro "Personalizado" y seleccione un rango de fechas.');
    });
}

function toggleFilters() {
    const content = document.getElementById('filtersContent');
    const chevron = document.getElementById('chevron');
    const text = document.getElementById('toggleText');
    const button = document.getElementById('toggleFilters');
    const hidden = content.classList.toggle('hidden');
    text.textContent = hidden ? 'Mostrar' : 'Ocultar';
    chevron?.classList.toggle('fa-chevron-down', hidden);
    chevron?.classList.toggle('fa-chevron-up', !hidden);
    button.setAttribute('aria-expanded', String(!hidden));
    content.setAttribute('aria-hidden', String(hidden));
}

function loadData() {
    let url = `${API_URL}?filter=${encodeURIComponent(currentFilter)}`;

    if (currentFilter === 'custom') {
        const startDate = document.getElementById('startDate').value;
        const endDate = document.getElementById('endDate').value;
        if (startDate && endDate) {
            url += `&start_date=${encodeURIComponent(startDate)}&end_date=${encodeURIComponent(endDate)}`;
        } else {
            return;
        }
    }

    const genderValue = genderSelect ? genderSelect.value : '';
    if (genderValue) url += `&gender=${encodeURIComponent(genderValue)}`;
    const ageMinValue = ageMinInput ? ageMinInput.value : ''; 
    if (ageMinValue) url += `&age_min=${ageMinValue}`;
    const ageMaxValue = ageMaxInput ? ageMaxInput.value : ''; 
    if (ageMaxValue) url += `&age_max=${ageMaxValue}`;

    console.log('🌐 REQUEST URL:', url);
    console.log('🎯 FILTRO ACTUAL:', currentFilter);
    
    fetch(url)
        .then(res => { 
            if (!res.ok) throw new Error(`HTTP ${res.status}`); 
            return res.json(); 
        })
        .then(payload => {
            console.log('====================================');
            console.log('📊 RESPUESTA COMPLETA DEL SERVIDOR:', payload);
            console.log('📋 Labels recibidos:', payload.labels);
            console.log('📈 Data recibidos:', payload.data);
            console.log('📅 Format recibido:', payload.date_format);
            console.log('👥 Total pacientes:', payload.total_pacientes);
            console.log('====================================');
            
            let labels = [];
            let data = [];
            
            // Usar directamente lo que viene del servidor
            if (Array.isArray(payload.labels) && Array.isArray(payload.data)) {
                labels = payload.labels;
                data = payload.data;
                console.log('✅ USANDO LABELS DEL SERVIDOR');
            } else if (Array.isArray(payload.meses)) {
                // Fallback antiguo
                labels = ['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre'];
                data = payload.meses;
                console.log('⚠️ USANDO FORMATO ANTIGUO');
            }

            console.log('🎨 Labels finales para gráfico:', labels);
            console.log('📊 Data finales para gráfico:', data);

            document.getElementById('totalCount').textContent = payload.total_pacientes || payload.total || 0;
            updateDateRangeLabel();
            updateChart(labels, data, payload.date_format || 'month');
        })
        .catch(err => {
            console.error('❌ Error cargando datos:', err);
            alert('Error al cargar datos de estadísticas. Por favor, verifica la conexión.');
        });
}

function updateDateRangeLabel() {
    const labelsMap = {
        'today': 'Hoy',
        'week': 'Últimos 7 días',
        'month': 'Últimos 30 días',
        'quarter': 'Últimos 90 días',
        'year': `Año ${new Date().getFullYear()}`,
        'custom': 'Rango Personalizado'
    };
    let label = labelsMap[currentFilter] || labelsMap['year'];
    if (currentFilter === 'custom') {
        const start = document.getElementById('startDate').value;
        const end = document.getElementById('endDate').value;
        if (start && end) label = `${start} a ${end}`;
    }
    const el = document.getElementById('dateRangeLabel');
    if (el) el.textContent = label;
}

function updateChart(labels, data, dateFormat) {
    const canvas = document.getElementById('pacientes-chart');
    const noDataMsg = document.getElementById('noDataMessage');
    if (!canvas) return;

    const hasData = Array.isArray(data) && data.some(v => Number(v) > 0);

    if (!hasData) {
        canvas.style.display = 'none';
        noDataMsg?.classList.remove('hidden');
        if (barChart) { barChart.destroy(); barChart = null; }
        return;
    }

    canvas.style.display = 'block';
    noDataMsg?.classList.add('hidden');

    console.log('📈 Actualizando gráfico con:', { labels, data, dateFormat });

    if (barChart) {
        barChart.data.labels = labels;
        barChart.data.datasets[0].data = data;
        barChart.update();
        return;
    }

    const ctx = canvas.getContext('2d');
    barChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Pacientes Atendidos',
                data: data,
                backgroundColor: 'rgba(0, 128, 0, 0.7)',
                borderColor: 'rgba(0, 128, 0, 1)',
                borderWidth: 1,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            aspectRatio: 2.8,
            scales: {
                yAxes: [{
                    ticks: {
                        beginAtZero: true,
                        stepSize: 1,
                        callback: val => Number.isInteger(val) ? val : '',
                    },
                    scaleLabel: {
                        display: true,
                        labelString: 'Número de Pacientes'
                    }
                }],
                xAxes: [{
                    scaleLabel: {
                        display: true,
                        labelString: dateFormat === 'month' ? 'Período' : (dateFormat === 'week' ? 'Semanas' : 'Período')
                    }
                }]
            },
            tooltips: {
                mode: 'index',
                intersect: false,
            },
            legend: {
                display: true,
                position: 'top',
            }
        }
    });

    canvas.onclick = function(evt) {
        const points = barChart.getElementsAtEventForMode(evt, 'nearest', { intersect: true }, true);
        if (points.length) {
            const index = points[0].index;
            const mesNombre = labels[index];

            Swal.fire({
                title: `Información`,
                text: `Utiliza el filtro de período personalizado. Use "Reporte por Rango" para generar PDF en otros periodos.`,
                icon: 'info',
                confirmButtonColor: '#3085d6',
                confirmButtonText: 'Entendido'
            });
        }
    };
}  