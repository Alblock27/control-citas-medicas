// estadisticas_patologias.js

// Variables globales
let pieChart = null;
let timelineChart = null;
let allData = [];
let currentFilter = 'year';
let selectedPatologiaCodigo = null;

const patologiaColors = {};

function generateColor(index, total) {
    const hue = (index * 360 / total) % 360;
    const saturation = 65 + (index % 3) * 10;
    const lightness = 50 + (index % 2) * 10;
    return `hsl(${hue}, ${saturation}%, ${lightness}%)`;
}

document.addEventListener('DOMContentLoaded', function() {
    initEventListeners();
    loadData();
    loadTimelineData();
    addTimelineToggleButton();
});

function initEventListeners() {
    document.getElementById('toggleFilters').addEventListener('click', toggleFilters);

    // Botones de filtro de fecha
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            currentFilter = this.dataset.filter;
            
            if (currentFilter === 'custom') {
                document.getElementById('customDateInputs').classList.remove('hidden');
            } else {
                document.getElementById('customDateInputs').classList.add('hidden');
                loadData();
                loadTimelineData();
            }
        });
    });

    // Fechas personalizadas
    document.getElementById('startDate').addEventListener('change', function() {
        if (currentFilter === 'custom' && document.getElementById('endDate').value) {
            loadData();
            loadTimelineData();
        }
    });

    document.getElementById('endDate').addEventListener('change', function() {
        if (currentFilter === 'custom' && document.getElementById('startDate').value) {
            loadData();
            loadTimelineData();
        }
    });
    
    // NUEVOS FILTROS DEMOGRÁFICOS
    document.getElementById('generoFilter').addEventListener('change', function() {
        loadData();
        loadTimelineData();
    });

    document.getElementById('edadMin').addEventListener('change', function() {
        loadData();
        loadTimelineData();
    });

    document.getElementById('edadMax').addEventListener('change', function() {
        loadData();
        loadTimelineData();
    });

    // Cerrar lista de pacientes
    document.getElementById('closePatientsBtn').addEventListener('click', closePatients);
}

function toggleFilters() {
    const content = document.getElementById('filtersContent');
    const chevron = document.getElementById('chevron');
    const text = document.getElementById('toggleText');
    
    content.classList.toggle('hidden');
    chevron.classList.toggle('rotate');
    text.textContent = content.classList.contains('hidden') ? 'Mostrar' : 'Ocultar';
}

function loadData() {
    const API_URL = window.API_PATOLOGIAS_DATA_URL || '/api_patologias_data/';
    let url = API_URL + "?filter=" + currentFilter;
    
    if (currentFilter === 'custom') {
        const startDate = document.getElementById('startDate').value;
        const endDate = document.getElementById('endDate').value;
        if (startDate && endDate) {
            url += `&start_date=${startDate}&end_date=${endDate}`;
        } else {
            return;
        }
    }
    
    // Agregar filtros adicionales
    const genero = document.getElementById('generoFilter').value;
    if (genero && genero !== 'todos') {
        url += `&genero=${encodeURIComponent(genero)}`;
    }
    
    const edadMin = document.getElementById('edadMin').value;
    if (edadMin) {
        url += `&edad_min=${edadMin}`;
    }
    
    const edadMax = document.getElementById('edadMax').value;
    if (edadMax) {
        url += `&edad_max=${edadMax}`;
    }

    fetch(url)
        .then(response => response.json())
        .then(data => {
            allData = data.data;
            updateUI(data);
        })
        .catch(error => {
            console.error('Error:', error);
        });
}

function loadTimelineData() {
    const TIMELINE_URL = window.API_PATOLOGIAS_TIMELINE_URL || '/api_patologias_timeline/';
    let url = TIMELINE_URL + "?filter=" + currentFilter;
    
    if (currentFilter === 'custom') {
        const startDate = document.getElementById('startDate').value;
        const endDate = document.getElementById('endDate').value;
        if (startDate && endDate) {
            url += `&start_date=${startDate}&end_date=${endDate}`;
        } else {
            return;
        }
    }

    // Agregar filtros adicionales también al timeline
    const genero = document.getElementById('generoFilter').value;
    if (genero && genero !== 'todos') {
        url += `&genero=${encodeURIComponent(genero)}`;
    }
    
    const edadMin = document.getElementById('edadMin').value;
    if (edadMin) {
        url += `&edad_min=${edadMin}`;
    }
    
    const edadMax = document.getElementById('edadMax').value;
    if (edadMax) {
        url += `&edad_max=${edadMax}`;
    }

    fetch(url)
        .then(response => response.json())
        .then(data => {
            updateTimelineChart(data);
        })
        .catch(error => {
            console.error('Error:', error);
        });
}

function updateUI(data) {
    // Actualizar total de PACIENTES
    document.getElementById('totalCount').textContent = data.total;
    
    // Agregar contador de patologías únicas
    const totalPatologiasElement = document.getElementById('totalPatologias');
    if (totalPatologiasElement) {
        totalPatologiasElement.textContent = data.total_patologias_unicas;
    }
    
    updateDateRangeLabel();

    // Generar colores
    data.data.forEach((item, index) => {
        if (!patologiaColors[item.codigo]) {
            patologiaColors[item.codigo] = generateColor(index, data.data.length);
        }
    });

    // Actualizar gráficos y estadísticas
    updateChart(data.data);
    updatePatologiasList(data.data);
    updateStatistics(data);
    closePatients();
}

function updateStatistics(fullData) {
    const data = fullData.data; 
    const globalGenderCounts = fullData.por_genero;

    if (data.length === 0) {
        document.getElementById('statsGrid').style.display = 'none';
        document.getElementById('breakdownContainer').style.display = 'none';
        return;
    }

    document.getElementById('statsGrid').style.display = 'grid';
    document.getElementById('breakdownContainer').style.display = 'block';

    let totalMasculino = globalGenderCounts.Masculino;
    let totalFemenino = globalGenderCounts.Femenino;

    let edadGrupos = {};
    data.forEach(item => {
        Object.keys(item.por_edad).forEach(grupo => {
            edadGrupos[grupo] = (edadGrupos[grupo] || 0) + item.por_edad[grupo];
        });
    });

    let maxGrupo = '';
    let maxCount = 0;
    Object.keys(edadGrupos).forEach(grupo => {
        if (edadGrupos[grupo] > maxCount) {
            maxCount = edadGrupos[grupo];
            maxGrupo = grupo;
        }
    });
    document.getElementById('statEdadMayor').textContent = maxGrupo || '-';

    document.getElementById('statMasculino').textContent = totalMasculino;
    document.getElementById('statFemenino').textContent = totalFemenino;
    // Se eliminó el contador para 'Prefiere no decirlo' por petición del cliente.

    const genderBreakdown = document.getElementById('genderBreakdown');
    genderBreakdown.innerHTML = `
        <div class="breakdown-item">
            <div class="breakdown-item-value">${totalMasculino}</div>
            <div class="breakdown-item-label">Masculino</div>
        </div>
        <div class="breakdown-item">
            <div class="breakdown-item-value">${totalFemenino}</div>
            <div class="breakdown-item-label">Femenino</div>
        </div>
        <!-- Se omite la categoría 'Prefiere no decirlo' del desglose visual -->
    `;

    const ageBreakdown = document.getElementById('ageBreakdown');
    ageBreakdown.innerHTML = '';
    Object.keys(edadGrupos).sort().forEach(grupo => {
        ageBreakdown.innerHTML += `
            <div class="breakdown-item">
                <div class="breakdown-item-value">${edadGrupos[grupo]}</div>
                <div class="breakdown-item-label">${grupo} años</div>
            </div>
        `;
    });
}

function updateTimelineChart(data) {
    const canvas = document.getElementById('timelineChart');
    const card = document.getElementById('timelineCard');
    const toggleBtn = document.getElementById('toggleTimelineBtn');
    
    if (!data.datasets || data.datasets.length === 0) {
        // Si no hay datos, ocultar el botón y el card
        if (toggleBtn) {
            toggleBtn.style.display = 'none';
        }
        card.style.display = 'none';
        if (timelineChart) {
            timelineChart.destroy();
            timelineChart = null;
        }
        return;
    }

    // Si hay datos, mostrar el botón pero mantener el card oculto
    if (toggleBtn) {
        toggleBtn.style.display = 'flex';
    }
    
    // IMPORTANTE: Mantener el card oculto hasta que el usuario presione el botón
    // NO cambiar card.style.display aquí

    let formattedLabels = data.labels.map(label => {
        if (data.date_format === 'month') {
            const [year, month] = label.split('-');
            const monthNames = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];
            return monthNames[parseInt(month) - 1] + ' ' + year;
        } else if (data.date_format === 'week') {
            return label.replace('W', 'Sem ');
        } else {
            return label;
        }
    });

    const chartDatasets = data.datasets.map((dataset, index) => {
        const dataInts = (dataset.data || []).map(v => Number.isFinite(v) ? Math.round(v) : 0);

        const shortName = getNombreCorto(dataset.label);
        const color = patologiaColors[dataset.codigo] || generateColor(index, data.datasets.length);

        return {
            label: shortName,
            data: dataInts,
            borderColor: color,
            backgroundColor: color.replace(')', ', 0.1)').replace('hsl', 'hsla'),
            tension: 0.4,
            fill: false,
            pointRadius: 4,
            pointHoverRadius: 6,
            pointBackgroundColor: color,
            pointBorderColor: '#fff',
            pointBorderWidth: 2
        };
    });

    const totalData = data.labels.map((_, i) => {
        return data.datasets.reduce((sum, dataset) => sum + (Number.isFinite(dataset.data[i]) ? Math.round(dataset.data[i]) : 0), 0);
    });

    chartDatasets.unshift({
        label: 'Total General',
        data: totalData,
        borderColor: '#667eea',
        backgroundColor: 'rgba(102, 126, 234, 0.1)',
        tension: 0.4,
        fill: true,
        pointRadius: 6, 
        pointHoverRadius: 8,
        pointBackgroundColor: '#667eea',
        pointBorderColor: '#fff',
        pointBorderWidth: 3,
        borderWidth: 3,
        hidden: false
    });

    const chartData = {
        labels: formattedLabels,
        datasets: chartDatasets
    };

    if (timelineChart) {
        timelineChart.destroy();
    }

    const ctx = canvas.getContext('2d');
    timelineChart = new Chart(ctx, {
        type: 'line',
        data: chartData,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                yAxes: [{
                    ticks: {
                        beginAtZero: true,
                        stepSize: 1,
                        precision: 0,
                        callback: function(value, index, values) {
                            return Number.isInteger(value) ? value : '';
                        }
                    },
                    scaleLabel: {
                        display: true,
                        labelString: 'Número de Casos'
                    }
                }],
                xAxes: [{
                    scaleLabel: {
                        display: true,
                        labelString: 'Período'
                    }
                }]
            },
            tooltips: {
                mode: 'index',
                intersect: false,
                callbacks: {
                    label: function(tooltipItem, data) {
                        return data.datasets[tooltipItem.datasetIndex].label + ': ' + Math.round(tooltipItem.yLabel) + ' casos';
                    }
                }
            },
            legend: {
                display: true,
                position: 'top'
            }
        }
    });
}

function updateDateRangeLabel() {
    const labels = {
        'today': 'Hoy',
        'week': 'Última Semana',
        'month': 'Último Mes',
        'quarter': 'Último Trimestre',
        'year': 'Año 2025',
        'custom': 'Rango Personalizado'
    };

    let label = labels[currentFilter];
    
    if (currentFilter === 'custom') {
        const start = document.getElementById('startDate').value;
        const end = document.getElementById('endDate').value;
        if (start && end) {
            label = `${start} a ${end}`;
        }
    }

    document.getElementById('dateRangeLabel').textContent = label;
}

function updateChart(data) {
    const canvas = document.getElementById('pieChart');
    const noDataMsg = document.getElementById('noDataMessage');

    if (data.length === 0) {
        canvas.style.display = 'none';
        noDataMsg.classList.remove('hidden');
        if (pieChart) {
            pieChart.destroy();
            pieChart = null;
        }
        return;
    }

    canvas.style.display = 'block';
    noDataMsg.classList.add('hidden');

    // Ordenar por cantidad
    data.sort((a, b) => b.count - a.count);

    const chartData = {
        labels: data.map(item => getNombreCorto(item.codigo)),
        datasets: [{
            data: data.map(item => item.count),
            backgroundColor: data.map(item => patologiaColors[item.codigo]),
            borderWidth: 2,
            borderColor: '#fff'
        }]
    };

    if (pieChart) {
        pieChart.destroy();
    }

    const ctx = canvas.getContext('2d');
    pieChart = new Chart(ctx, {
        type: 'pie',
        data: chartData,
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.parsed || 0;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((value / total) * 100).toFixed(1);
                            return `${label}: ${value} pacientes (${percentage}%)`;
                        }
                    }
                }
            },
            onClick: (event, elements) => {
                if (elements.length > 0) {
                    const index = elements[0].index;
                    const patologia = data[index];
                    showPatients(patologia);
                }
            }
        }
    });
}

function updatePatologiasList(data) {
    const list = document.getElementById('patologiasList');
    list.innerHTML = '';

    data.sort((a, b) => b.count - a.count);

    data.forEach((item, index) => {
        const color = patologiaColors[item.codigo];
        const div = document.createElement('div');
        div.className = 'patologia-item';
        div.onclick = () => showPatients(item);

        div.innerHTML = `
            <div class="patologia-content" style="display: flex; align-items: center; gap: 10px;">
                <div class="color-box" style="background-color: ${color}"></div>
                <span class="patologia-name" style="color: #333;">${getNombreCorto(item.codigo)}</span>
            </div>
            <span class="patologia-count" style="color: ${color}; font-weight: bold;">${item.count}</span>
        `;

        list.appendChild(div);
    });
}

function getNombreCorto(codigo) {
    const match = codigo.match(/^([^(]+)/);
    return match ? match[1].trim() : codigo;
}

// estadisticas_patologias.js - MODIFICACIÓN FUNCIÓN showPatients

function showPatients(patologia) {
    // ⭐ SOLUCIÓN ROBUSTA: Pasar código como parámetro GET en lugar de URL
    
    // Construir URL base (sin el código en la ruta)
    let pdfUrl = `/reporte_patologia_individual/`;
    
    // Agregar parámetros de filtro
    const params = new URLSearchParams();
    
    // 🔧 IMPORTANTE: Pasar el código completo como parámetro GET
    params.append('codigo', patologia.codigo);
    params.append('filter', currentFilter);
    
    // Fechas personalizadas
    if (currentFilter === 'custom') {
        const startDate = document.getElementById('startDate').value;
        const endDate = document.getElementById('endDate').value;
        if (startDate && endDate) {
            params.append('start_date', startDate);
            params.append('end_date', endDate);
        }
    }
    
    // Filtro de género
    const genero = document.getElementById('generoFilter').value;
    if (genero && genero !== 'todos') {
        params.append('genero', genero);
    }
    
    // Filtros de edad
    const edadMin = document.getElementById('edadMin').value;
    if (edadMin) {
        params.append('edad_min', edadMin);
    }
    
    const edadMax = document.getElementById('edadMax').value;
    if (edadMax) {
        params.append('edad_max', edadMax);
    }
    
    // Construir URL completa
    const fullUrl = pdfUrl + '?' + params.toString();
    
    // Abrir PDF en nueva pestaña
    window.open(fullUrl, '_blank');
    
    // Opcional: Mostrar mensaje de confirmación
    showNotification('Generando reporte PDF...', 'info');
}

// ⭐ FUNCIÓN AUXILIAR: Mostrar notificaciones
function showNotification(message, type = 'info') {
    let notification = document.getElementById('pdf-notification');
    
    if (!notification) {
        notification = document.createElement('div');
        notification.id = 'pdf-notification';
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 15px 20px;
            background: ${type === 'info' ? '#667eea' : '#28a745'};
            color: white;
            border-radius: 8px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            z-index: 10000;
            animation: slideIn 0.3s ease-out;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        `;
        document.body.appendChild(notification);
        
        const style = document.createElement('style');
        style.textContent = `
            @keyframes slideIn {
                from { transform: translateX(400px); opacity: 0; }
                to { transform: translateX(0); opacity: 1; }
            }
            @keyframes slideOut {
                from { transform: translateX(0); opacity: 1; }
                to { transform: translateX(400px); opacity: 0; }
            }
        `;
        document.head.appendChild(style);
    }
    
    notification.textContent = message;
    notification.style.display = 'block';
    
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => { notification.style.display = 'none'; }, 300);
    }, 3000);
}

// Mantener closePatients por compatibilidad
function closePatients() {
    const section = document.getElementById('patientsSection');
    if (section) {
        section.classList.add('hidden');
    }
    selectedPatologiaCodigo = null;
}

function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('es-ES', { 
        year: 'numeric', 
        month: 'long', 
        day: 'numeric' 
    });
}

// NUEVA FUNCIÓN: Agregar botón de toggle para el timeline
function addTimelineToggleButton() {
    const timelineCard = document.getElementById('timelineCard');
    
    // Crear el botón si no existe
    if (!document.getElementById('toggleTimelineBtn')) {
        const toggleBtn = document.createElement('button');
        toggleBtn.id = 'toggleTimelineBtn';
        toggleBtn.className = 'toggle-timeline-btn';
        toggleBtn.style.display = 'none'; // Oculto por defecto hasta que haya datos
        toggleBtn.innerHTML = `
            <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" style="width: 20px; height: 20px; margin-right: 8px;">
                <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline>
            </svg>
            <span id="toggleTimelineText">Mostrar Evolución Temporal</span>
            <svg id="timelineChevron" class="icon chevron-timeline" viewBox="0 0 24 24" fill="none" stroke="currentColor" style="width: 20px; height: 20px; margin-left: 8px;">
                <polyline points="6 9 12 15 18 9"/>
            </svg>
        `;
        
        // Insertar el botón antes del timelineCard
        timelineCard.parentNode.insertBefore(toggleBtn, timelineCard);
        
        // ASEGURAR que el timeline esté completamente oculto al inicio
        timelineCard.style.display = 'none';
        
        // Agregar evento click
        toggleBtn.addEventListener('click', function() {
            const isHidden = timelineCard.style.display === 'none';
            const chevron = document.getElementById('timelineChevron');
            const text = document.getElementById('toggleTimelineText');
            
            if (isHidden) {
                // Mostrar el gráfico
                timelineCard.style.display = 'block';
                chevron.style.transform = 'rotate(180deg)';
                text.textContent = 'Ocultar Evolución Temporal';
            } else {
                // Ocultar el gráfico
                timelineCard.style.display = 'none';
                chevron.style.transform = 'rotate(0deg)';
                text.textContent = 'Mostrar Evolución Temporal';
            }
        });
    }
}