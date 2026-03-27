
import os
import re

file_path = r"c:/Users/Suus/Documents/consultorio medico tipo II/templates/historial/reporte_paciente_historial.html"

# Content to write - bypassing regex complexity by just overwriting the file with the known good content
# since we know exactly what it should be.

content = """{% load static %}

<!DOCTYPE html>
<html lang="es">

<head>
    <meta charset="UTF-8">
    <title>Historial Individual</title>
    <style type="text/css">
    {{ inline_css|safe }}
    </style>
</head>

<body>

<div id="footer_content">
    <div style="text-align:right; border-top:1px solid #ccc;">
        Página <pdf:pagenumber>
    </div>
</div>

    <table class="header-table">
        <tr>
            <td rowspan="3" style="text-align:center;">
                <strong>Sistema Público Nacional de Salud</strong>
            </td>
            <td colspan="3" class="title-cell">REGISTRO DE PACIENTES ATENDIDOS</td>
            <td rowspan="3">
                <table class="date-table">
                    <tr><td colspan="3" style="background:#f0f0f0; font-weight:bold;">FECHA DE EMISIÓN</td></tr>
                    <tr><td>Día</td><td>Mes</td><td>Año</td></tr>
                    <tr><td>{% now "d" %}</td><td>{% now "m" %}</td><td>{% now "Y" %}</td></tr>
                </table>
            </td>
        </tr>

        <tr>
            <td class="info-cell"><strong>MUNICIPIO:</strong> Guanare</td>
            <td class="info-cell"><strong>Estado:</strong> Portuguesa</td>
            <td class="info-cell"><strong>ASIC:</strong> El Progreso</td>
        </tr>

        <tr>
            <td colspan="3" class="info-cell"></td>
        </tr>
    </table>

<table class="main-table">
    <thead>
        <tr>
            <th>N°</th>
            <th>PACIENTE</th>
            <th>EDAD</th>
            <th>CÉDULA</th>
            <th>GENERO</th>
            <th>MÉDICO TRATANTE</th>
            <th>FECHA</th>
            <th>DIAGNÓSTICO / MOTIVO</th>
        </tr>
    </thead>

    <tbody>
        {% for h in historiales %}
        <tr>
            <td class="text-center">{{ forloop.counter }}</td>

            <td>{{ h.paciente.nombre_p }} {{ h.paciente.apellido_p }}</td>

            <td class="text-center">{{ h.paciente.edad }}</td>

            <td class="text-center">{% with tipo=h.paciente.get_tip_doc_display|default:h.paciente.tip_doc|default:"V" %}{{ tipo }}-{{ h.paciente.cedula }}{% endwith %}</td>

            <td class="text-center">{{ h.paciente.sexo }}</td>

            <td>{{ h.medico.nombre_med }} {{ h.medico.apellido_med }}</td>

            <td class="text-center">
                {% if h.consulta %}
                    {{ h.consulta.f_consul|date:"d/m/Y" }}
                {% else %}
                    -
                {% endif %}
            </td>

            <td>
                {% if h.consulta %}
                    {% if h.consulta.patologia_codigo %}
                        {{ h.consulta.patologia_codigo }}
                    {% else %}
                        {{ h.consulta.diagnostico|default:"-"|truncatechars:50 }}
                    {% endif %}
                {% else %}
                    -
                {% endif %}
            </td>
        </tr>
        {% empty %}
        <tr>
            <td colspan="8" class="text-center">Sin historiales.</td>
        </tr>
        {% endfor %}
    </tbody>
</table>

</body>
</html>"""

try:
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Successfully overwrote: {file_path}")
    
    # Read back to confirm
    with open(file_path, 'r', encoding='utf-8') as f:
        read_content = f.read()
        if "{{ inline_css|safe }}" in read_content:
            print("Verification Successful: Tag found locally.")
        else:
            print("Verification Failed: Tag NOT found locally.")

except Exception as e:
    print(f"Error: {e}")
