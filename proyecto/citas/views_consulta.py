from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib import messages
from .models import Paciente, Consulta, Cita, Historial
from .forms import ConsultaForm, PacienteForm
from django.utils import timezone
from .funciones import complementarContexto, get_patologias_opciones
from .models import Medico
from django.db import IntegrityError
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_exempt


@method_decorator(ensure_csrf_cookie, name='dispatch')
class AgregarConsulta(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request):
        # Pasar el form sin argumentos, el form se encargará de filtrar las citas
        form = ConsultaForm()
        patologias = [label for value, label in get_patologias_opciones() if value]

        # Filtrar citas por la fecha actual
        fecha_actual = timezone.now().date()
        # Solo obtener citas del día actual que no tengan consulta asociada
        citas = Cita.objects.select_related('paciente').filter(
            f_cita=fecha_actual,
            consulta__isnull=True  # Solo citas que no tengan consulta
        )

        citas_data = []
        for c in citas:
            if c.paciente:
                p = c.paciente
                citas_data.append({
                    'id': c.id_cita,
                    'nombre': p.nombre_p,
                    'apellido': p.apellido_p,
                    'cedula': p.cedula,
                    'edad': p.edad,
                    'sexo': p.get_sexo_display() if hasattr(p, 'get_sexo_display') else p.sexo,
                    'direccion': p.direccion,
                })

        contexto = {'form': form, 'patologias': patologias, 'citas_data': citas_data}
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'agregar_consulta.html', contexto)

    def post(self, request):
        # Verificar si el POST es una emergencia por el flag 'es_emergencia'
        if str(request.POST.get('es_emergencia', '')).lower() == 'true':
            # Procesar registro de paciente de emergencia
            try:
                datos_paciente = {
                    'tip_doc': request.POST.get('tip_doc'),
                    'cedula': request.POST.get('cedula'),
                    'nombre_p': request.POST.get('nombre_p'),
                    'apellido_p': request.POST.get('apellido_p'),
                    'edad': request.POST.get('edad'),
                    'f_nac': request.POST.get('f_nac'),
                    'sexo': request.POST.get('sexo'),
                    'direccion': request.POST.get('direccion'),
                    'cod_telef': request.POST.get('cod_telef_p'),
                    'telefono_movil': request.POST.get('telefono_movil_p'),
                }

                # Si no se envió edad, calcularla a partir de la fecha de nacimiento
                if not datos_paciente.get('edad') and datos_paciente.get('f_nac'):
                    try:
                        from datetime import date
                        y, m, d = datos_paciente['f_nac'].split('-')
                        nacimiento = date(int(y), int(m), int(d))
                        hoy = date.today()
                        edad_calc = hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))
                        datos_paciente['edad'] = str(edad_calc)
                    except Exception:
                        # dejar como vino; la validación del form se encargará
                        pass

                # Normalizar cadenas vacías a None para evitar errores de integridad
                for k, v in list(datos_paciente.items()):
                    if v is None or (isinstance(v, str) and v.strip() == ''):
                        datos_paciente[k] = None

                paciente_form = PacienteForm(datos_paciente)
                if paciente_form.is_valid():
                    # Crear el paciente
                    paciente = Paciente(
                        tip_doc=paciente_form.cleaned_data['tip_doc'],
                        cedula=paciente_form.cleaned_data['cedula'],
                        nombre_p=paciente_form.cleaned_data['nombre_p'],
                        apellido_p=paciente_form.cleaned_data['apellido_p'],
                        edad=paciente_form.cleaned_data['edad'],
                        f_nac=paciente_form.cleaned_data['f_nac'],
                        sexo=paciente_form.cleaned_data['sexo'],
                        direccion=paciente_form.cleaned_data['direccion'],
                        cod_telef=paciente_form.cleaned_data['cod_telef'],
                        telefono_movil=paciente_form.cleaned_data['telefono_movil'],
                        f_sistema=timezone.now().date()
                    )
                    try:
                        paciente.save()
                        # Seleccionar un médico disponible para asignar a la cita/historial
                        medico = Medico.objects.first()
                        if medico is None:
                            # No hay médicos configurados; devolver error explicativo
                            return JsonResponse({
                                'success': False,
                                'error': 'No hay médicos configurados en el sistema. No se puede crear la cita de emergencia.'
                            })

                        # Crear una cita de emergencia asignando el médico encontrado
                        motivo = request.POST.get('motivo') or 'Emergencia'
                        cita = Cita.objects.create(
                            paciente=paciente,
                            medico=medico,
                            f_cita=timezone.now().date(),
                            motiv_c=motivo,
                            tension_arterial="Regular"
                        )

                        # Obtener el tipo de consulta del formulario
                        tipo_consulta = request.POST.get('tipo_consulta', 'NC')

                        # Si es una reconsulta, buscar el historial previo del paciente
                        if tipo_consulta == 'REC':
                            historial_previo = Historial.objects.filter(
                                paciente=paciente
                            ).order_by('-consulta__f_consul').first()

                        # Guardar patologia como diagnóstico si no se provee detalle de diagnóstico
                        consulta = Consulta.objects.create(
                            cita=cita,
                            diagnostico=request.POST.get('patologia', '') or '',
                            tratamiento='',
                            conducta_seguida=request.POST.get('conducta_seguida', ''),
                            patologia_codigo=request.POST.get('patologia', '') or None,
                            f_consul=timezone.now().date()
                        )
                        # Crear el historial (medico es obligatorio en el modelo, por eso usamos el mismo medico asignado)
                        Historial.objects.create(
                            consulta=consulta,
                            medico=medico,
                            paciente=paciente
                        )
                        return JsonResponse({
                            'success': True,
                            'redirect_url': '/listar_consultas/'
                        })
                    except IntegrityError as e:
                        msg = str(e)
                        field_errors = {}
                        if 'citas_paciente.cedula' in msg or 'cedula' in msg:
                            field_errors['cedula'] = ['Ya existe un paciente con esta cédula.']
                        if 'citas_paciente.telefono_movil' in msg or 'telefono_movil' in msg:
                            field_errors['telefono_movil'] = ['El número de teléfono ya está asignado a otro paciente.']
                        if field_errors:
                            return JsonResponse({'success': False, 'error': 'Error de integridad', 'field_errors': field_errors})
                        return JsonResponse({'success': False, 'error': msg})
                    except Exception as e:
                        return JsonResponse({
                            'success': False,
                            'error': str(e)
                        })
                else:
                    errores = {}
                    for field, errors in paciente_form.errors.items():
                        errores[field] = [str(error) for error in errors]
                    return JsonResponse({
                        'success': False,
                        'error': "Datos inválidos del paciente",
                        'field_errors': errores
                    })
            except Exception as e:
                import traceback
                tb = traceback.format_exc()
                print('ERROR en AgregarConsulta (emergencia):', e)
                print(tb)
                return JsonResponse({'success': False, 'error': 'Error interno del servidor', 'debug': str(e)}, status=500)

        # Procesar consulta normal
        form = ConsultaForm(request.POST)
        if form.is_valid():
            # Usar el campo opcional 'patologia' como diagnóstico
            consulta = Consulta(
                cita=form.cleaned_data['cita'],
                diagnostico=form.cleaned_data.get('patologia', '') or '',
                tratamiento='',  # Este campo podría actualizarse si es necesario
                conducta_seguida=form.cleaned_data.get('conducta_seguida', ''),
                patologia_codigo=form.cleaned_data.get('patologia', '') or None,
                f_consul=timezone.now().date()
            )
            consulta.save()
            medico = consulta.cita.medico
            paciente = consulta.cita.paciente
            historial = Historial(
                consulta=consulta,
                medico=medico,
                paciente=paciente
            )
            historial.save()
            messages.success(request, 'Consulta registrada exitosamente.',extra_tags='confir')
            return redirect('listar_consultas')
        else:
            patologias = [label for value, label in get_patologias_opciones() if value]
            citas = Cita.objects.select_related('paciente').all()
            citas_data = []
            for c in citas:
                if c.paciente:
                    p = c.paciente
                    citas_data.append({
                        'id': c.id_cita,
                        'nombre': p.nombre_p,
                        'apellido': p.apellido_p,
                        'cedula': p.cedula,
                        'edad': p.edad,
                        'sexo': p.get_sexo_display() if hasattr(p, 'get_sexo_display') else p.sexo,
                        'direccion': p.direccion,
                    })
            contexto = {'form': form, 'patologias': patologias, 'citas_data': citas_data}
            contexto = complementarContexto(contexto, request.user)
            return render(request, 'agregar_consulta.html', contexto)


@csrf_exempt
def agregar_consulta_emergencia(request):
    """Endpoint ligero para registrar pacientes de emergencia desde la modal AJAX.
    Responde JSON.
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=405)

    datos_paciente = {
        'tip_doc': request.POST.get('tip_doc'),
        'cedula': request.POST.get('cedula'),
        'nombre_p': request.POST.get('nombre_p'),
        'apellido_p': request.POST.get('apellido_p'),
        'edad': request.POST.get('edad'),
        'f_nac': request.POST.get('f_nac'),
        'sexo': request.POST.get('sexo'),
        'direccion': request.POST.get('direccion'),
        'cod_telef': request.POST.get('cod_telef_p'),
        'telefono_movil': request.POST.get('telefono_movil_p'),
    }

    # Normalizar vacíos
    for k, v in list(datos_paciente.items()):
        if v is None or (isinstance(v, str) and v.strip() == ''):
            datos_paciente[k] = None

    paciente_form = PacienteForm(datos_paciente)
    if not paciente_form.is_valid():
        errores = {field: [str(e) for e in errs] for field, errs in paciente_form.errors.items()}
        return JsonResponse({'success': False, 'error': 'Datos inválidos del paciente', 'field_errors': errores})

    paciente = Paciente(
        tip_doc=paciente_form.cleaned_data['tip_doc'],
        cedula=paciente_form.cleaned_data['cedula'],
        nombre_p=paciente_form.cleaned_data['nombre_p'],
        apellido_p=paciente_form.cleaned_data['apellido_p'],
        edad=paciente_form.cleaned_data['edad'],
        f_nac=paciente_form.cleaned_data['f_nac'],
        sexo=paciente_form.cleaned_data['sexo'],
        direccion=paciente_form.cleaned_data['direccion'],
        cod_telef=paciente_form.cleaned_data.get('cod_telef') or None,
        telefono_movil=paciente_form.cleaned_data.get('telefono_movil') or None,
        f_sistema=timezone.now().date()
    )
    try:
        paciente.save()
        medico = Medico.objects.first()
        if medico is None:
            return JsonResponse({'success': False, 'error': 'No hay médicos configurados en el sistema.'})

        motivo = request.POST.get('motivo') or 'Emergencia'
        cita = Cita.objects.create(paciente=paciente, medico=medico, f_cita=timezone.now().date(), motiv_c=motivo, tension_arterial='Regular')
        consulta = Consulta.objects.create(cita=cita, diagnostico=request.POST.get('patologia', '') or '', tratamiento='', conducta_seguida=request.POST.get('conducta_seguida', ''), patologia_codigo=request.POST.get('patologia', '') or None, f_consul=timezone.now().date())
        Historial.objects.create(consulta=consulta, medico=medico, paciente=paciente)
        return JsonResponse({'success': True, 'redirect_url': '/listar_consultas/'})
    except IntegrityError as e:
        msg = str(e)
        field_errors = {}
        if 'cedula' in msg:
            field_errors['cedula'] = ['Ya existe un paciente con esta cédula.']
        if 'telefono_movil' in msg:
            field_errors['telefono_movil'] = ['El número de teléfono ya está asignado a otro paciente.']
        if field_errors:
            return JsonResponse({'success': False, 'error': 'Error de integridad', 'field_errors': field_errors})
        return JsonResponse({'success': False, 'error': msg})
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print('ERROR en agregar_consulta_emergencia:', e)
        print(tb)
        return JsonResponse({'success': False, 'error': 'Error interno del servidor', 'debug': str(e)}, status=500)