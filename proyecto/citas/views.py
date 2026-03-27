from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.http import HttpResponseRedirect, JsonResponse, HttpResponse
from django.contrib import messages
from .models import Paciente, Consulta, Cita, Historial, Medico, Usuario
from .forms import PacienteForm, ConsultaForm, CitaForm, HistorialForm, MedicoForm, LoginFormulario, UsuarioForm, PerfilForm, cambia_passwordForm
from django.contrib.auth import authenticate, login, logout
from .funciones import complementarContexto, get_patologias_opciones
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.models import User
from datetime import datetime, timedelta, time, date
from django.core.exceptions import ValidationError
from django.contrib.auth.decorators import login_required
from django.template.loader import get_template
from xhtml2pdf import pisa
from django.db.models import Count, Q
from django.db.models.functions import ExtractMonth
import calendar
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_exempt
import json
from django.conf import settings
from pathlib import Path

@csrf_exempt
def verificar_usuario(request):
    """Verifica si un usuario existe"""
    if request.method == 'POST':
        usuario = request.POST.get('usuario', '').strip()
        
        if not usuario:
            return JsonResponse({'existe': False})
        
        # Verificar si existe en la tabla Usuario
        existe = Usuario.objects.filter(nombre_usuario=usuario).exists()
        
        return JsonResponse({'existe': existe})
    
    return JsonResponse({'existe': False})


@csrf_exempt
def verificar_preguntas(request):
    """Verifica las respuestas a las preguntas de seguridad"""
    if request.method == 'POST':
        usuario_nombre = request.POST.get('usuario', '').strip()
        respuesta1 = request.POST.get('respuesta1', '').strip().lower()
        respuesta2 = request.POST.get('respuesta2', '').strip().lower()
        respuesta3 = request.POST.get('respuesta3', '').strip().lower()
        
        try:
            usuario = Usuario.objects.get(nombre_usuario=usuario_nombre)
            
            # Comparar respuestas (sin distinción de mayúsculas)
            correcta1 = (usuario.pregunta1 or '').lower() == respuesta1
            correcta2 = (usuario.pregunta2 or '').lower() == respuesta2
            correcta3 = (usuario.pregunta3 or '').lower() == respuesta3
            
            if correcta1 and correcta2 and correcta3:
                return JsonResponse({'correcto': True})
            else:
                return JsonResponse({'correcto': False})
        
        except Usuario.DoesNotExist:
            return JsonResponse({'correcto': False})
    
    return JsonResponse({'correcto': False})


@csrf_exempt
def cambiar_contraseña_recuperar(request):
    """Cambia la contraseña del usuario después de verificar las preguntas"""
    if request.method == 'POST':
        usuario_nombre = request.POST.get('usuario', '').strip()
        nueva_contraseña = request.POST.get('nueva_contraseña', '').strip()
        
        if not usuario_nombre or not nueva_contraseña:
            return JsonResponse({'success': False, 'error': 'Faltan datos'})
        
        if len(nueva_contraseña) != 8:
            return JsonResponse({'success': False, 'error': 'La contraseña debe tener 8 caracteres'})
        
        try:
            # Actualizar en la tabla Usuario
            usuario = Usuario.objects.get(nombre_usuario=usuario_nombre)
            usuario.contraseña = nueva_contraseña
            usuario.save()
            
            # Actualizar también en User de Django
            try:
                user = User.objects.get(username=usuario_nombre)
                user.set_password(nueva_contraseña)
                user.save()
            except User.DoesNotExist:
                pass
            
            return JsonResponse({'success': True})
        
        except Usuario.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Usuario no encontrado'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Método no permitido'})

@login_required
def perfil_view(request):
    usuario, creado = Usuario.objects.get_or_create(
        nombre_usuario=request.user.username,
        defaults={
            'name': getattr(request.user, 'first_name', '') or '',
            'last_name': getattr(request.user, 'last_name', '') or '',
            'email': getattr(request.user, 'email', '') or '',
            'f_sistema': date.today(),
            'h_sistema': datetime.now().time(),
        }
    )

    if request.method == 'POST':
        # Si se envió el formulario de Seguridad (solo preguntas), procesarlo primero
        if 'pregunta1' in request.POST or 'pregunta2' in request.POST or 'pregunta3' in request.POST:
            p1 = request.POST.get('pregunta1', '').strip()
            p2 = request.POST.get('pregunta2', '').strip()
            p3 = request.POST.get('pregunta3', '').strip()
            if p1 or p2 or p3:
                try:
                    if p1:
                        usuario.pregunta1 = p1.lower()
                    if p2:
                        usuario.pregunta2 = p2.lower()
                    if p3:
                        usuario.pregunta3 = p3.lower()
                    usuario.save()
                    messages.success(request, 'Preguntas de seguridad actualizadas correctamente.')
                except Exception as e:
                    messages.error(request, 'No se pudieron guardar las preguntas de seguridad: ' + str(e))
            else:
                messages.info(request, 'No se han proporcionado nuevas respuestas a las preguntas de seguridad.')
            return redirect('perfil')

        form = PerfilForm(request.POST)
        if form.is_valid():
            # Campos básicos (solo actualizar si vienen en el form)
            usuario.nombre_usuario = form.cleaned_data.get('nombre_usuario', usuario.nombre_usuario)
            usuario.name = form.cleaned_data.get('name', usuario.name)
            usuario.last_name = form.cleaned_data.get('last_name', usuario.last_name)
            usuario.cod_telef_p = form.cleaned_data.get('cod_telef_p') or usuario.cod_telef_p
            usuario.telefono_movil_p = form.cleaned_data.get('telefono_movil_p') or usuario.telefono_movil_p
            usuario.email = form.cleaned_data.get('email', usuario.email)

            # --- Manejo teléfono de casa ---
            cod_telef_casa_p = form.cleaned_data.get('cod_telef_casa_p') or ''
            telefono_casa_p = form.cleaned_data.get('telefono_casa_p') or ''

            # Si se envía sólo uno de los dos, mostrar error y no guardar
            if (bool(cod_telef_casa_p) and not bool(telefono_casa_p)) or (bool(telefono_casa_p) and not bool(cod_telef_casa_p)):
                messages.error(request, 'Debe ingresar tanto el código como el número de teléfono de casa, o dejar ambos vacíos.')
                contexto = {'form': form, 'usuario': usuario}
                contexto = complementarContexto(contexto, request.user)
                return render(request, 'opciones/perfil.html', contexto)

            # Guardar ambos (o limpiar si ambos vacíos)
            if cod_telef_casa_p and telefono_casa_p:
                usuario.cod_telef_casa_p = cod_telef_casa_p
                usuario.telefono_casa_p = telefono_casa_p
            else:
                usuario.cod_telef_casa_p = ''
                usuario.telefono_casa_p = ''

            # Preguntas de seguridad: actualizar SOLO si el usuario escribe una nueva respuesta
            p1 = form.cleaned_data.get('pregunta1')
            p2 = form.cleaned_data.get('pregunta2')
            p3 = form.cleaned_data.get('pregunta3')
            if p1:
                usuario.pregunta1 = p1.lower()
            if p2:
                usuario.pregunta2 = p2.lower()
            if p3:
                usuario.pregunta3 = p3.lower()

            usuario.save()

            # Si existe un User de Django vinculado, actualizar nombre y email allí también
            try:
                django_user = User.objects.get(username=usuario.nombre_usuario)
                django_user.first_name = usuario.name or ''
                django_user.last_name = usuario.last_name or ''
                django_user.email = usuario.email or ''
                django_user.save()
            except User.DoesNotExist:
                pass

            messages.success(request, 'Perfil actualizado correctamente.')
            return redirect('perfil')

        # Si el form no es válido, intentar fallback: ¿se intentó actualizar SOLO las preguntas?
        p1 = request.POST.get('pregunta1', '').strip()
        p2 = request.POST.get('pregunta2', '').strip()
        p3 = request.POST.get('pregunta3', '').strip()

        if p1 or p2 or p3:
            # validar mínimamente (no aceptar cadenas muy cortas si hace falta)
            try:
                if p1:
                    usuario.pregunta1 = p1.lower()
                if p2:
                    usuario.pregunta2 = p2.lower()
                if p3:
                    usuario.pregunta3 = p3.lower()
                usuario.save()
                messages.success(request, 'Preguntas de seguridad actualizadas correctamente.')
                return redirect('perfil')
            except Exception as e:
                messages.error(request, 'No se pudieron guardar las preguntas de seguridad: ' + str(e))
                # seguir y mostrar errores del formulario a continuación

        # mostrar errores del formulario para los demás campos
        # añadimos detalles para que el usuario sepa qué falló
        for field, errors in form.errors.items():
            for err in errors:
                messages.error(request, f"{field}: {err}")

    else:
        # Mantener las preguntas vacías en el formulario por seguridad (no mostrar respuestas actuales)
        form = PerfilForm(initial={
            'nombre_usuario': usuario.nombre_usuario,
            'name': usuario.name,
            'last_name': usuario.last_name,
            'cod_telef_p': usuario.cod_telef_p,
            'telefono_movil_p': usuario.telefono_movil_p,
            'cod_telef_casa_p': getattr(usuario, 'cod_telef_casa_p', '') or '',
            'telefono_casa_p': getattr(usuario, 'telefono_casa_p', '') or '',
            'email': usuario.email,
            'rol': usuario.get_rol_display() if hasattr(usuario, 'get_rol_display') else usuario.rol,
            'pregunta1': '',
            'pregunta2': '',
            'pregunta3': '',
        })

    contexto = {'form': form, 'usuario': usuario}
    contexto = complementarContexto(contexto, request.user)
    return render(request, 'opciones/perfil.html', contexto)

class cambia_password(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request):
        form = cambia_passwordForm()
        contexto = {'form': form}
        return render(request, 'opciones/cambia_password.html', contexto)

    def post(self, request):
        form = cambia_passwordForm(request.POST)
        
        if form.is_valid():
            nueva_contra = form.cleaned_data['contraseña']
            
            # Validación adicional de seguridad
            if len(nueva_contra) != 8:
                messages.error(request, 'La contraseña debe tener exactamente 8 caracteres.')
                return render(request, 'opciones/cambia_password.html', {'form': form})
            
            try:
                # Actualizar en tabla Usuario
                usuario = Usuario.objects.get(nombre_usuario=request.user.username)
                usuario.contraseña = nueva_contra
                usuario.save()
                
                # Actualizar en User de Django
                user = User.objects.get(username=usuario.nombre_usuario)
                user.set_password(nueva_contra)
                user.save()
                
                messages.success(request, 'Contraseña actualizada correctamente. Por favor, inicia sesión nuevamente.')
                
                # Cerrar sesión para que inicie sesión con la nueva contraseña
                logout(request)
                return redirect('login')
                
            except Usuario.DoesNotExist:
                messages.error(request, 'Usuario no encontrado.')
                return render(request, 'opciones/cambia_password.html', {'form': form})
            except Exception as e:
                messages.error(request, f'Error al actualizar la contraseña: {str(e)}')
                return render(request, 'opciones/cambia_password.html', {'form': form})
        else:
            # Mostrar errores del formulario
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, error)
        
        return render(request, 'opciones/cambia_password.html', {'form': form})

class RegistrarUsuario(View):
    def post(self, request):
        intentos = request.session.get('registro_intentos', 0)
        if intentos >= 4:
            messages.error(request, 'Has superado el número máximo de intentos de registro. Intenta más tarde.')
            return redirect('login')
        
        nombre_usuario = request.POST.get('nombre_usuario', '').strip()
        contraseña = request.POST.get('contraseña', '').strip()
        rol = request.POST.get('rol', '').strip()
        
        # Obtener respuestas de preguntas de seguridad
        pregunta1 = request.POST.get('pregunta1', '').strip()
        pregunta2 = request.POST.get('pregunta2', '').strip()
        pregunta3 = request.POST.get('pregunta3', '').strip()
        
        # Validaciones
        if not nombre_usuario or not contraseña or not rol:
            messages.error(request, 'Todos los campos son obligatorios.')
            request.session['registro_intentos'] = intentos + 1
            return redirect('login')
        
        if len(contraseña) != 8:
            messages.error(request, 'La contraseña debe tener exactamente 8 caracteres.')
            request.session['registro_intentos'] = intentos + 1
            return redirect('login')
        
        if not pregunta1 or not pregunta2 or not pregunta3:
            messages.error(request, 'Debes responder todas las preguntas de seguridad.')
            request.session['registro_intentos'] = intentos + 1
            return redirect('login')
        
        from datetime import date, datetime
        f_sistema = date.today()
        h_sistema = datetime.now().time()
        
        if not Usuario.objects.filter(nombre_usuario=nombre_usuario).exists():
            Usuario.objects.create(
                nombre_usuario=nombre_usuario,
                contraseña=contraseña,
                rol=rol,
                f_sistema=f_sistema,
                h_sistema=h_sistema,
                name='',
                last_name='',
                email='',
                pregunta1=pregunta1.lower(),  # Guardar en minúsculas para comparación
                pregunta2=pregunta2.lower(),
                pregunta3=pregunta3.lower()
            )
            if not User.objects.filter(username=nombre_usuario).exists():
                user = User.objects.create_user(username=nombre_usuario, password=contraseña)
                user.save()
            
            messages.success(request, '¡Tu cuenta ha sido creada exitosamente! Ahora puedes iniciar sesión.')
            request.session['registro_intentos'] = 0
            return redirect('login')
        else:
            messages.error(request, 'El nombre de usuario ya existe. Por favor elige otro.')
            request.session['registro_intentos'] = intentos + 1
            return redirect('login')

class Login(View):
       def get(self, request):
           if request.user.is_authenticated:
               return redirect('panel')
           form = LoginFormulario()
           registro_form = UsuarioForm()
           return render(request, 'login.html', {'form': form, 'registro_form': registro_form})
       def post(self, request):
           form = LoginFormulario(request.POST)
           registro_form = UsuarioForm()
           if form.is_valid():
               usuario = form.cleaned_data['username']
               clave = form.cleaned_data['password']
               usuario_auth = authenticate(request, username=usuario, password=clave)
               if usuario_auth is not None:
                   usuario_obj = Usuario.objects.filter(nombre_usuario=usuario).first()
                   if usuario_obj:
                       request.session['rol'] = usuario_obj.rol
                   login(request, usuario_auth)
                   
                   request.session['show_welcome'] = True
                   
                   return redirect('panel')
               else:
                   messages.error(request, "Usuario o contraseña incorrectos.")
           return render(request, 'login.html', {'form': form, 'registro_form': registro_form})
       
class Panel(LoginRequiredMixin, View):
       login_url = '/login'
       redirect_field_name = None
       
       def get(self, request):
           from datetime import date
           
           show_welcome = False
           if 'show_welcome' in request.session:
               show_welcome = True
               del request.session['show_welcome']
           
           contexto = {
               'usuario': request.user.username,
               'id_usuario': request.user.id,
               'nombre': request.user.first_name,
               'apellido': request.user.last_name,
               'correo': request.user.email,
               'fecha': date.today(),
               'show_welcome': show_welcome,
           }
           contexto = complementarContexto(contexto, request.user)
           return render(request, 'panel.html', contexto)
   
   
    
class Salir(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None
    def get(self, request):
        logout(request)
        return HttpResponseRedirect(reverse('login'))

class ListarPacientes(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request):
        rol = request.session.get('rol')
        q = request.GET.get('q', '').strip()
        
        # CAMBIO: Ordenar por id descendente (más recientes primero)
        # Búsqueda unificada: 'q' puede ser cédula, nombre/apellido o patología/diagnóstico

        pacientes = Paciente.objects.all().order_by('-id_paciente').distinct()
        
        if q:
            pacientes = pacientes.filter(
                Q(cedula__icontains=q) | Q(nombre_p__icontains=q) | Q(apellido_p__icontains=q)
            )

        # PAGINACIÓN
        page_size = 10
        paginator = Paginator(pacientes, page_size)
        page_number = request.GET.get('page')
        
        try:
            page_obj = paginator.get_page(page_number)
        except EmptyPage:
            page_obj = paginator.page(1)
        
        base_q = request.GET.copy()
        if 'page' in base_q:
            base_q.pop('page')
        base_query = base_q.urlencode()
        
        total_count = paginator.count
        start_index = page_obj.start_index() if total_count else 0
        end_index = page_obj.end_index() if total_count else 0
        current = page_obj.number
        total_pages = paginator.num_pages
        window = 2
        start_page = max(1, current - window)
        end_page = min(total_pages, current + window)
        page_range_display = range(start_page, end_page + 1)

        contexto = {
            'tabla': page_obj,
            'page_obj': page_obj,
            'paginator': paginator,
            'base_query': base_query,
            'q': q,
            'puede_editar': rol == 'medico',
            'puede_eliminar': rol == 'medico',
            'total_count': total_count,
            'start_index': start_index,
            'end_index': end_index,
            'page_range_display': page_range_display,
            'start_page': start_page,
            'end_page': end_page,
            'current_page': current,
            'total_pages': total_pages,
        }
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'paciente/listar_pacientes.html', contexto)

class AgregarPaciente(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request):
        form = PacienteForm()
        contexto = {'form': form}
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'paciente/agregar_paciente.html', contexto)

    def post(self, request):
        form = PacienteForm(request.POST)
        if form.is_valid():
            from datetime import date
            f_sistema_val = date.today()

        # Obtener valores del formulario
            cedula_val = form.cleaned_data['cedula']
            edad_val = form.cleaned_data.get('edad', '')
            telefono_val = form.cleaned_data.get('telefono_movil')
            cod_telef_val = request.POST.get('cod_telef', '0412')
        
        # VALIDACIÓN DE EDAD MÍNIMA
            if not edad_val and form.cleaned_data.get('f_nac'):
                f_nac = form.cleaned_data['f_nac']
                hoy = date.today()
                edad_calculada = hoy.year - f_nac.year - ((hoy.month, hoy.day) < (f_nac.month, f_nac.day))
                edad_val = str(edad_calculada)
            
            # Validar edad mínima
                if edad_calculada < 5:
                    form.add_error('f_nac', 'El paciente debe tener al menos 5 años de edad.')
                    contexto = {'form': form}
                    contexto = complementarContexto(contexto, request.user)
                    return render(request, 'paciente/agregar_paciente.html', contexto)
        
        # Si ya tiene edad, validar
            if edad_val:
                try:
                    edad_int = int(edad_val)
                    if edad_int < 5:
                        form.add_error('edad', 'El paciente debe tener al menos 5 años de edad.')
                        contexto = {'form': form}
                        contexto = complementarContexto(contexto, request.user)
                        return render(request, 'paciente/agregar_paciente.html', contexto)
                except ValueError:
                    pass
        
            # Validaciones previas
            if Paciente.objects.filter(cedula=cedula_val).exists():
                form.add_error('cedula', 'Ya existe un paciente con esta cédula.')
                contexto = {'form': form}
                contexto = complementarContexto(contexto, request.user)
                return render(request, 'paciente/agregar_paciente.html', contexto)

        # Solo validar teléfono si se proporciona
            if telefono_val:
                if Paciente.objects.filter(telefono_movil=telefono_val).exists():
                    form.add_error('telefono_movil', 'El número de teléfono ya está asignado a otro paciente.')
                    contexto = {'form': form}
                    contexto = complementarContexto(contexto, request.user)
                    return render(request, 'paciente/agregar_paciente.html', contexto)

        # Validar edad si está marcada como unique
            if Paciente._meta.get_field('edad').unique:
                if Paciente.objects.filter(edad=edad_val).exists():
                    form.add_error('edad', 'Ya existe un paciente con esta edad.')
                    contexto = {'form': form}
                    contexto = complementarContexto(contexto, request.user)
                    return render(request, 'paciente/agregar_paciente.html', contexto)

        # Crear paciente con todos los campos correctos
            paciente = Paciente(
                tip_doc=form.cleaned_data['tip_doc'],
                cedula=cedula_val,
                nombre_p=form.cleaned_data['nombre_p'],
                apellido_p=form.cleaned_data['apellido_p'],
                edad=edad_val,
                f_nac=form.cleaned_data['f_nac'],
                sexo=form.cleaned_data['sexo'],
                direccion=form.cleaned_data['direccion'],
                cod_telef=cod_telef_val if telefono_val else Paciente._meta.get_field('cod_telef').get_default(),
                telefono_movil=telefono_val or None,
                cod_telef_casa=form.cleaned_data.get('cod_telef_casa') or None,
                telefono_casa=form.cleaned_data.get('telefono_casa') or None,
                condicion=form.cleaned_data.get('condicion') or None,
                f_sistema=f_sistema_val
            )
        
            from django.db import IntegrityError
            try:
                paciente.save()
                messages.success(request, 'Paciente registrado exitosamente.', extra_tags='confir')
                return HttpResponseRedirect('/listar_pacientes')
            except IntegrityError as e:
                msg = str(e)
                if 'citas_paciente.cedula' in msg or 'cedula' in msg:
                    form.add_error('cedula', 'Ya existe un paciente con esta cédula.')
                elif 'citas_paciente.telefono_movil' in msg or 'telefono_movil' in msg:
                    form.add_error('telefono_movil', 'El número de teléfono ya está asignado a otro paciente.')
                elif 'citas_paciente.edad' in msg or 'edad' in msg:
                    form.add_error('edad', 'El valor de edad ya existe y no puede repetirse.')
                else:
                    form.add_error(None, 'No se pudo guardar el paciente debido a un conflicto de datos. Revisa los campos e inténtalo de nuevo.')
                contexto = {'form': form}
                contexto = complementarContexto(contexto, request.user)
                return render(request, 'paciente/agregar_paciente.html', contexto)
            except Exception as e:
                form.add_error(None, 'Ocurrió un error al guardar el paciente. Intenta de nuevo más tarde.')
                contexto = {'form': form}
                contexto = complementarContexto(contexto, request.user)
                return render(request, 'paciente/agregar_paciente.html', contexto)
        else:
            contexto = {'form': form}
            contexto = complementarContexto(contexto, request.user)
            return render(request, 'paciente/agregar_paciente.html', contexto)

# REEMPLAZAR en views.py la clase EditarPaciente completa por esta versión corregida:

class EditarPaciente(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request, p):
        paciente = get_object_or_404(Paciente, id_paciente=p)
        
        # CORRECCIÓN: Convertir fecha de nacimiento al formato correcto para el input date
        fecha_nacimiento = paciente.f_nac.strftime('%Y-%m-%d') if paciente.f_nac else ''
        
        # CORRECCIÓN: Inicializar form con TODOS los datos incluyendo teléfonos
        form = PacienteForm(initial={
            'tip_doc': paciente.tip_doc,
            'cedula': paciente.cedula,
            'nombre_p': paciente.nombre_p,
            'apellido_p': paciente.apellido_p,
            'f_nac': fecha_nacimiento,  # Fecha en formato correcto
            'edad': paciente.edad,
            'sexo': paciente.sexo,
            'direccion': paciente.direccion,
            'cod_telef': paciente.cod_telef or '',  # Código de móvil
            'telefono_movil': paciente.telefono_movil or '',  # Teléfono móvil
            'cod_telef_casa': paciente.cod_telef_casa or '',  # Código de casa
            'telefono_casa': paciente.telefono_casa or '',  # Teléfono de casa
            'condicion': paciente.condicion or '',
        })
        
        puede_editar = request.session.get('rol') == 'medico'

        # CORRECCIÓN: Pasar paciente completo con todos sus datos al contexto
        contexto = {
            'form': form, 
            'editar': True, 
            'puede_editar': puede_editar,
            'paciente': paciente,  # Pasar objeto paciente completo
            # Pasar datos de teléfono explícitamente para el template
            'tiene_tel_movil': bool(paciente.telefono_movil),
            'tiene_tel_casa': bool(paciente.telefono_casa),
        }
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'paciente/agregar_paciente.html', contexto)

    def post(self, request, p):
        paciente = get_object_or_404(Paciente, id_paciente=p)
        if request.session.get('rol') != 'medico':
            messages.error(request, 'No tienes permiso para editar pacientes.')
            return redirect('panel')

        form = PacienteForm(request.POST)
        if form.is_valid():
            nueva_cedula = form.cleaned_data['cedula']
            nuevo_telefono = form.cleaned_data.get('telefono_movil')
            
            # Validar duplicados excluyendo el paciente actual
            if nueva_cedula != paciente.cedula:
                if Paciente.objects.filter(cedula=nueva_cedula).exists():
                    form.add_error('cedula', 'Ya existe otro paciente con esta cédula.')
                    contexto = {
                        'form': form, 
                        'editar': True, 
                        'puede_editar': True,
                        'paciente': paciente,
                        'tiene_tel_movil': bool(paciente.telefono_movil),
                        'tiene_tel_casa': bool(paciente.telefono_casa),
                    }
                    contexto = complementarContexto(contexto, request.user)
                    return render(request, 'paciente/agregar_paciente.html', contexto)

            if nuevo_telefono and nuevo_telefono != paciente.telefono_movil:
                if Paciente.objects.filter(telefono_movil=nuevo_telefono).exists():
                    form.add_error('telefono_movil', 'El número de teléfono ya está asignado a otro paciente.')
                    contexto = {
                        'form': form, 
                        'editar': True, 
                        'puede_editar': True,
                        'paciente': paciente,
                        'tiene_tel_movil': bool(paciente.telefono_movil),
                        'tiene_tel_casa': bool(paciente.telefono_casa),
                    }
                    contexto = complementarContexto(contexto, request.user)
                    return render(request, 'paciente/agregar_paciente.html', contexto)

            # CORRECCIÓN: Actualizar TODOS los datos incluyendo teléfonos
            paciente.tip_doc = form.cleaned_data['tip_doc']
            paciente.cedula = nueva_cedula
            paciente.nombre_p = form.cleaned_data['nombre_p']
            paciente.apellido_p = form.cleaned_data['apellido_p']
            paciente.edad = form.cleaned_data['edad']
            paciente.f_nac = form.cleaned_data['f_nac']
            # Solo actualizar sexo si viene un valor válido (evitar limpiar por error)
            sexo_nuevo = form.cleaned_data.get('sexo')
            if sexo_nuevo:
                paciente.sexo = sexo_nuevo

            paciente.direccion = form.cleaned_data['direccion']
            paciente.condicion = form.cleaned_data.get('condicion') or None

            # Guardar correctamente los teléfonos: solo sobrescribir si el formulario
            # trae un valor no vacío; en caso contrario conservar el valor previo.
            cod_telef_nuevo = form.cleaned_data.get('cod_telef')
            if cod_telef_nuevo:
                paciente.cod_telef = cod_telef_nuevo

            if nuevo_telefono:
                paciente.telefono_movil = nuevo_telefono

            cod_telef_casa_nuevo = form.cleaned_data.get('cod_telef_casa')
            if cod_telef_casa_nuevo:
                paciente.cod_telef_casa = cod_telef_casa_nuevo

            telefono_casa_nuevo = form.cleaned_data.get('telefono_casa')
            if telefono_casa_nuevo:
                paciente.telefono_casa = telefono_casa_nuevo

            try:
                paciente.save()
                messages.success(request, 'Paciente actualizado exitosamente.')
                return HttpResponseRedirect('/listar_pacientes')
            except IntegrityError as e:
                msg = str(e)
                if 'cedula' in msg:
                    form.add_error('cedula', 'Ya existe otro paciente con esta cédula.')
                elif 'telefono_movil' in msg:
                    form.add_error('telefono_movil', 'El número de teléfono ya está asignado a otro paciente.')
                else:
                    form.add_error(None, 'No se pudo actualizar el paciente debido a un conflicto de datos.')
                contexto = {
                    'form': form, 
                    'editar': True, 
                    'puede_editar': True,
                    'paciente': paciente,
                    'tiene_tel_movil': bool(paciente.telefono_movil),
                    'tiene_tel_casa': bool(paciente.telefono_casa),
                }
                contexto = complementarContexto(contexto, request.user)
                return render(request, 'paciente/agregar_paciente.html', contexto)
        else:
            contexto = {
                'form': form, 
                'editar': True, 
                'puede_editar': True,
                'paciente': paciente,
                'tiene_tel_movil': bool(paciente.telefono_movil),
                'tiene_tel_casa': bool(paciente.telefono_casa),
            }
            contexto = complementarContexto(contexto, request.user)
            return render(request, 'paciente/agregar_paciente.html', contexto)

@login_required
def listar_historiales(request):
    query = request.GET.get('q', '')
    # Filtrar historiales por nombre de paciente o cédula
    historiales_list = Historial.objects.all().order_by('-id_historial')
    
    if query:
        historiales_list = historiales_list.filter(
            Q(consulta__cita__paciente__nombre_p__icontains=query) |
            Q(consulta__cita__paciente__apellido_p__icontains=query) |
            Q(consulta__cita__paciente__cedula__icontains=query)
        )

    # Lógica de Paginación (Igual que en pacientes)
    paginator = Paginator(historiales_list, 10)  # 10 registros por página
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Configuración del rango de páginas para el diseño
    current_page = page_obj.number
    total_pages = paginator.num_pages
    
    # Rango de visualización (ej: mostrar 3 páginas cerca de la actual)
    start_index = max(1, current_page - 1)
    end_index = min(total_pages, current_page + 1)
    page_range_display = range(start_index, end_index + 1)

    context = {
        'tabla': page_obj,
        'page_obj': page_obj,
        'total_count': historiales_list.count(),
        'current_page': current_page,
        'total_pages': total_pages,
        'page_range_display': page_range_display,
        'start_page': start_index,
        'end_page': end_index,
        'base_query': f"q={query}" if query else "",
        'puede_eliminar': request.user.groups.filter(name='Administrador').exists() or request.user.is_superuser
    }
    
    complementarContexto(context, request)
    return render(request, 'historial/listar_historiales.html', context)

class AgregarHistorial(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request):
        form = HistorialForm()
        contexto = {'form': form}
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'historial/agregar_historial.html', contexto)

    def post(self, request):
        form = HistorialForm(request.POST)
        if form.is_valid():
            historial = Historial(
                consulta=form.cleaned_data['consulta'],
                medico=form.cleaned_data['medico'],
                paciente=form.cleaned_data['paciente'],
            )
            historial.save()
            messages.success(request, 'Historial médico registrado exitosamente.',extra_tags='confir')
            return HttpResponseRedirect('/agregar_historial')
        else:
            contexto = {'form': form}
            contexto = complementarContexto(contexto, request.user)
            return render(request, 'historial/agregar_historial.html', contexto)

class EditarHistorial(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request, p):
        historial = get_object_or_404(Historial, id_historial=p)
        form = HistorialForm(initial={
            'consulta': historial.consulta,
            'medico': historial.medico,
            'paciente': historial.paciente,
        })
        contexto = {'form': form, 'editar': True}
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'historial/agregar_historial.html', contexto)

    def post(self, request, p):
        historial = get_object_or_404(Historial, id_historial=p)
        form = HistorialForm(request.POST)
        if form.is_valid():
            historial.consulta = form.cleaned_data['consulta']
            historial.medico = form.cleaned_data['medico']
            historial.paciente = form.cleaned_data['paciente']
            historial.save()
            messages.success(request, 'Historial médico actualizado exitosamente.')
            return HttpResponseRedirect('/listar_historiales')
        else:
            contexto = {'form': form, 'editar': True}
            contexto = complementarContexto(contexto, request.user)
            return render(request, 'historial/agregar_historial.html', contexto)
        
class ListarCitas(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request):
        rol = request.session.get('rol')
        q = request.GET.get('q', '').strip()
        
        # CAMBIO: Ordenar por id descendente (más recientes primero)
        # Búsqueda unificada: 'q' puede ser cédula, nombre/apellido o patología/diagnóstico

        citas = Cita.objects.all().order_by('-id_cita').distinct()
        
        if q:
            citas = citas.filter(
                Q(paciente__cedula__icontains=q) |
                Q(paciente__nombre_p__icontains=q) |
                Q(paciente__apellido_p__icontains=q)
            )
        
        # paginación
        page_size = 10
        paginator = Paginator(citas, page_size)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        base_q = request.GET.copy()
        if 'page' in base_q:
            base_q.pop('page')
        base_query = base_q.urlencode()
        
        total_count = paginator.count
        start_index = page_obj.start_index() if total_count else 0
        end_index = page_obj.end_index() if total_count else 0
        current = page_obj.number
        total_pages = paginator.num_pages
        window = 2
        start_page = max(1, current - window)
        end_page = min(total_pages, current + window)
        page_range_display = range(start_page, end_page + 1)

        contexto = {
            'tabla': page_obj,
            'page_obj': page_obj,
            'paginator': paginator,
            'base_query': base_query,
            'q': q,
            'puede_editar': rol == 'medico',
            'puede_eliminar': rol == 'medico',
            'total_count': total_count,
            'start_index': start_index,
            'end_index': end_index,
            'page_range_display': page_range_display,
            'start_page': start_page,
            'end_page': end_page,
            'current_page': current,
            'total_pages': total_pages,
        }
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'cita/listar_citas.html', contexto)

class AgregarCita(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request):
        form = CitaForm()
        contexto = {'form': form}
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'cita/agregar_cita.html', contexto)

    def post(self, request):
        form = CitaForm(request.POST)
        
        if form.is_valid():
            paciente = form.cleaned_data['paciente']
            medico = form.cleaned_data['medico']
            fecha = form.cleaned_data['f_cita']
            motivo = form.cleaned_data['motiv_c']
            
            tension_arterial = 'Regular'

            cita = Cita(
                paciente=paciente,
                medico=medico,
                tension_arterial=tension_arterial,
                f_cita=fecha,
                motiv_c=motivo,
            )
            cita.save()
            messages.success(request, 'Cita registrada exitosamente.', extra_tags='confir')
            return HttpResponseRedirect('/listar_citas')

        contexto = {'form': form}
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'cita/agregar_cita.html', contexto)

class EditarCita(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request, p):
        cita = get_object_or_404(Cita, id_cita=p)
        
        # CORRECCIÓN: Mantener TODOS los datos originales
        # Asegurar formato ISO para el campo date (YYYY-MM-DD)
        fecha_str = cita.f_cita.strftime('%Y-%m-%d') if getattr(cita, 'f_cita', None) else ''
        form = CitaForm(initial={
            'paciente': cita.paciente,
            'medico': cita.medico,
            'f_cita': fecha_str,
            'motiv_c': cita.motiv_c,
        })
        
        contexto = {
            'form': form, 
            'editar': True,
            'cita': cita,  # Pasar cita completa con todos los datos
            'paciente_readonly': True,
            'medico_readonly': True,
        }
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'cita/agregar_cita.html', contexto)

    def post(self, request, p):
        cita = get_object_or_404(Cita, id_cita=p)
        # Usar el formulario para validar y convertir la fecha a tipo `date`
        form = CitaForm(request.POST)
        if not form.is_valid():
            messages.error(request, 'Por favor corrige los errores en el formulario.')
            contexto = {
                'form': form,
                'editar': True,
                'cita': cita,
                'paciente_readonly': True,
                'medico_readonly': True,
            }
            contexto = complementarContexto(contexto, request.user)
            return render(request, 'cita/agregar_cita.html', contexto)

        # Solo actualizar los campos que deben cambiar; tomar valores limpios
        try:
            fecha = form.cleaned_data.get('f_cita')
            motivo = form.cleaned_data.get('motiv_c')

            # No tocar paciente ni médico
            if fecha:
                cita.f_cita = fecha
            if motivo is not None:
                cita.motiv_c = motivo

            cita.save()
            messages.success(request, 'Cita actualizada exitosamente.')
            return HttpResponseRedirect('/listar_citas')

        except Exception as e:
            messages.error(request, f'Error al actualizar la cita: {str(e)}')
            contexto = {
                'form': form,
                'editar': True,
                'cita': cita,
                'paciente_readonly': True,
                'medico_readonly': True,
            }
            contexto = complementarContexto(contexto, request.user)
            return render(request, 'cita/agregar_cita.html', contexto)

class VerCita(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request, p):
        cita = get_object_or_404(Cita, id_cita=p)
        contexto = {'cita': cita}
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'cita/ver_cita.html', contexto)

# Asegúrate de que estas importaciones existen al inicio de tu views.py
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
# ...

class ListarConsultas(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request):
        rol = request.session.get('rol')
        q = request.GET.get('q', '').strip()
        
        # 1. Obtener el QuerySet completo (o filtrado)
        consultas_list = Consulta.objects.all().order_by('-id_consulta').distinct()
        
        if q:
            # Lógica de filtrado de consultas...
            consultas_list = consultas_list.filter(
                Q(cita__paciente__cedula__icontains=q) |
                Q(cita__paciente__nombre_p__icontains=q) |
                Q(cita__paciente__apellido_p__icontains=q) |
                Q(patologia_codigo__icontains=q) |
                Q(diagnostico__icontains=q)
            )
        
        # 2. Implementar Paginación
        paginator = Paginator(consultas_list, 10)  # Muestra 10 consultas por página
        page_number = request.GET.get('page')
        
        try:
            page_obj = paginator.get_page(page_number)
        except PageNotAnInteger:
            # Si el parámetro 'page' no es un número, mostrar la primera página
            page_obj = paginator.get_page(1)
        except EmptyPage:
            # Si la página está fuera de rango, mostrar la última página
            page_obj = paginator.get_page(paginator.num_pages)
            
        # 3. Construir el contexto
        contexto = {
            # CRÍTICO: 'tabla' ahora solo contiene los objetos de la página actual
            'tabla': page_obj.object_list, 
            
            # CRÍTICO: Se pasa el objeto de paginación completo, necesario para la numeración continua
            'page_obj': page_obj, 
            
            'q': q,
            'puede_editar': rol == 'medico',
            'puede_eliminar': rol == 'medico',
        }
        
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'consulta/listar_consultas.html', contexto)

@method_decorator(ensure_csrf_cookie, name='dispatch')
class AgregarConsulta(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request):
        form = ConsultaForm()
        patologias = [label for value, label in get_patologias_opciones() if value]

        fecha_actual = timezone.now().date()
        citas = Cita.objects.select_related('paciente').filter(
            f_cita=fecha_actual,
            consulta__isnull=True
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

        medicos = Medico.objects.all().order_by('nombre_med', 'apellido_med')
        contexto = {'form': form, 'patologias': patologias, 'citas_data': citas_data, 'medicos': medicos}
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'consulta/agregar_consulta.html', contexto)

    def post(self, request):
        if str(request.POST.get('es_emergencia', '')).lower() == 'true':
            return self.procesar_emergencia(request)
        
        return self.procesar_consulta_normal(request)

    def _guardar_patologias(self, consulta, patologias_codigos):
        """
        Guarda las patologías seleccionadas en ConsultaPatologia.
        """
        from .models import ConsultaPatologia
        
        opciones_patologias = dict(get_patologias_opciones())
        patologias_nombres = []
        
        print(f"DEBUG: Guardando patologías para consulta {consulta.id_consulta}")
        print(f"DEBUG: Patologías recibidas: {patologias_codigos}")
        
        for codigo in patologias_codigos:
            if not codigo or not codigo.strip():
                continue
            
            nombre_completo = opciones_patologias.get(codigo, codigo)
            
            print(f"DEBUG: Creando ConsultaPatologia - Código: {codigo}, Nombre: {nombre_completo}")
            
            # Crear registro individual para cada patología
            cp = ConsultaPatologia.objects.create(
                consulta=consulta,
                patologia_nombre=nombre_completo,
                patologia_codigo=codigo
            )
            print(f"DEBUG: ConsultaPatologia creada con ID: {cp.id}")
            
            patologias_nombres.append(nombre_completo)
        
        # Actualizar campos legacy en Consulta
        if patologias_nombres:
            consulta.diagnostico = ', '.join(patologias_nombres)
            consulta.patologia_codigo = patologias_codigos[0]  # Primera patología
            consulta.save()
            print(f"DEBUG: Consulta actualizada - diagnostico: {consulta.diagnostico}")
        else:
            print("DEBUG: No se guardaron patologías - lista vacía")

    def procesar_emergencia(self, request):
        try:
            print("DEBUG: Iniciando procesar_emergencia")
            
            datos_paciente = {
                'tip_doc': request.POST.get('tip_doc', 'V'),
                'cedula': request.POST.get('cedula', '').strip(),
                'nombre_p': request.POST.get('nombre_p', '').strip(),
                'apellido_p': request.POST.get('apellido_p', '').strip(),
                'edad': request.POST.get('edad', '').strip(),
                'f_nac': request.POST.get('f_nac', '').strip(),
                'sexo': request.POST.get('sexo', ''),
                'direccion': request.POST.get('direccion', '').strip(),
                'cod_telef': request.POST.get('cod_telef_p', '0212'),
                'telefono_movil': request.POST.get('telefono_movil_p', '').strip(),
            }

            # Asegurar que la inicial del nombre y apellido esté en mayúscula
            for _k in ('nombre_p', 'apellido_p'):
                v = datos_paciente.get(_k)
                if isinstance(v, str) and v:
                    v = v.strip()
                    datos_paciente[_k] = v[:1].upper() + v[1:]

            # Calcular edad si no se envió
            if not datos_paciente.get('edad') and datos_paciente.get('f_nac'):
                try:
                    from datetime import date
                    y, m, d = datos_paciente['f_nac'].split('-')
                    nacimiento = date(int(y), int(m), int(d))
                    hoy = date.today()
                    edad_calc = hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))
                    datos_paciente['edad'] = str(edad_calc)
                except Exception:
                    pass

            # Normalizar vacíos a None
            for k, v in list(datos_paciente.items()):
                if v is None or (isinstance(v, str) and v.strip() == ''):
                    datos_paciente[k] = None

            # Validar que los campos requeridos tengan valor
            campos_requeridos = ['cedula', 'nombre_p', 'apellido_p', 'f_nac', 'sexo', 'direccion']
            errores_campo = {}
            
            for campo in campos_requeridos:
                if not datos_paciente.get(campo):
                    errores_campo[campo] = [f'El campo {campo} es obligatorio.']
            
            if errores_campo:
                return JsonResponse({
                    'success': False,
                    'error': 'Faltan campos obligatorios',
                    'field_errors': errores_campo
                })

            # Verificar duplicados antes de crear
            if Paciente.objects.filter(cedula=datos_paciente['cedula']).exists():
                return JsonResponse({
                    'success': False,
                    'error': 'Ya existe un paciente con esta cédula',
                    'field_errors': {'cedula': ['Ya existe un paciente con esta cédula.']}
                })

            # Crear paciente
            paciente = Paciente(
                tip_doc=datos_paciente['tip_doc'],
                cedula=datos_paciente['cedula'],
                nombre_p=datos_paciente['nombre_p'],
                apellido_p=datos_paciente['apellido_p'],
                edad=datos_paciente.get('edad', '0'),
                f_nac=datos_paciente['f_nac'],
                sexo=datos_paciente['sexo'],
                direccion=datos_paciente['direccion'],
                cod_telef=datos_paciente.get('cod_telef', '0212'),
                telefono_movil=datos_paciente.get('telefono_movil'),
                f_sistema=timezone.now().date()
            )
            
            try:
                paciente.save()
                print(f"DEBUG: Paciente creado con ID: {paciente.id_paciente}")
            except IntegrityError as e:
                msg = str(e)
                field_errors = {}
                if 'cedula' in msg:
                    field_errors['cedula'] = ['Ya existe un paciente con esta cédula.']
                if 'telefono_movil' in msg:
                    field_errors['telefono_movil'] = ['El número de teléfono ya está asignado.']
                return JsonResponse({
                    'success': False,
                    'error': 'Error de integridad',
                    'field_errors': field_errors
                })

            # Obtener médico
            medico = Medico.objects.first()
            if not medico:
                paciente.delete()
                return JsonResponse({
                    'success': False,
                    'error': 'No hay médicos configurados en el sistema.'
                })

            # Crear cita
            motivo = request.POST.get('motivo', 'Emergencia').strip()
            if not motivo:
                motivo = 'Emergencia'
                
            cita = Cita.objects.create(
                paciente=paciente,
                medico=medico,
                f_cita=timezone.now().date(),
                motiv_c=motivo,
                tension_arterial="Regular"
            )
            print(f"DEBUG: Cita creada con ID: {cita.id_cita}")

            # Obtener datos de la consulta
            tipo_consulta = request.POST.get('tipo_consulta', 'NC')
            conducta_seguida = request.POST.get('conducta_seguida', '').strip()

            # Obtener patologías seleccionadas
            patologias_seleccionadas = request.POST.getlist('patologias_seleccionadas[]')
            print(f"DEBUG: Patologías seleccionadas en POST: {patologias_seleccionadas}")

            # Crear consulta
            consulta = Consulta.objects.create(
                cita=cita,
                paciente=paciente,
                medico=medico,
                tipo_consulta=tipo_consulta,
                diagnostico='',
                tratamiento='',
                conducta_seguida=conducta_seguida,
                patologia_codigo='',
                f_consul=timezone.now().date()
            )
            print(f"DEBUG: Consulta creada con ID: {consulta.id_consulta}")

            # Guardar patologías
            self._guardar_patologias(consulta, patologias_seleccionadas)

            # Crear historial
            Historial.objects.create(
                consulta=consulta,
                medico=medico,
                paciente=paciente
            )

            return JsonResponse({
                'success': True,
                'redirect_url': '/listar_consultas/'
            })

        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            print('ERROR en procesar_emergencia:', e)
            print(tb)
            return JsonResponse({
                'success': False,
                'error': f'Error interno: {str(e)}'
            }, status=500)

    def procesar_consulta_normal(self, request):
        form = ConsultaForm(request.POST)
        if form.is_valid():
            cita = form.cleaned_data['cita']
            tipo_consulta = form.cleaned_data.get('tipo_consulta', 'NC')
            conducta_seguida = form.cleaned_data.get('conducta_seguida', '').strip()

            # Obtener patologías seleccionadas
            patologias_seleccionadas = request.POST.getlist('patologias_seleccionadas[]')
            print(f"DEBUG: Patologías seleccionadas en consulta normal: {patologias_seleccionadas}")

            consulta = Consulta(
                cita=cita,
                paciente=cita.paciente,
                medico=cita.medico,
                tipo_consulta=tipo_consulta,
                diagnostico='',
                tratamiento='',
                conducta_seguida=conducta_seguida,
                patologia_codigo='',
                f_consul=timezone.now().date()
            )
            consulta.save()
            print(f"DEBUG: Consulta normal creada con ID: {consulta.id_consulta}")

            # Guardar patologías
            self._guardar_patologias(consulta, patologias_seleccionadas)

            historial = Historial(
                consulta=consulta,
                medico=cita.medico,
                paciente=cita.paciente
            )
            historial.save()

            messages.success(request, 'Consulta registrada exitosamente.', extra_tags='confir')
            return redirect('listar_consultas')
        else:
            patologias = [label for value, label in get_patologias_opciones() if value]
            citas = Cita.objects.select_related('paciente').filter(
                f_cita=timezone.now().date(),
                consulta__isnull=True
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
            medicos = Medico.objects.all().order_by('nombre_med', 'apellido_med')
            contexto = {'form': form, 'patologias': patologias, 'citas_data': citas_data, 'medicos': medicos}
            contexto = complementarContexto(contexto, request.user)
            return render(request, 'consulta/agregar_consulta.html', contexto)

from django.views import View
from django.http import JsonResponse
from .models import Cita # Asegúrate de importar Cita y Paciente

class ObtenerDatosPacienteCita(View):
    def get(self, request, cita_id, *args, **kwargs):
        try:
            # 1. Obtener la cita
            cita = Cita.objects.select_related('paciente').get(pk=cita_id)
            paciente = cita.paciente
            
            # 2. CONVERSIÓN DE CLAVES: Mapear del Modelo (nombre_p) al JS (nombre)
            response_data = {
                # Solución: Usar la clave 'nombre' y 'apellido'
                'nombre': paciente.nombre_p,
                'apellido': paciente.apellido_p,
                
                # Estas claves ya coinciden
                'cedula': paciente.cedula,
                'edad': paciente.edad,
                'sexo': paciente.sexo,
                'direccion': paciente.direccion,
            }
            
            return JsonResponse(response_data)

        except Cita.DoesNotExist:
            return JsonResponse({'error': 'Cita o paciente no encontrado'}, status=404)
        except Exception as e:
            # Puedes usar un logger o simplemente imprimir para debuggear
            print(f"Error en ObtenerDatosPacienteCita: {e}")
            return JsonResponse({'error': 'Error interno del servidor'}, status=500)
        
@csrf_exempt
def agregar_consulta_emergencia(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=405)

    datos_paciente = {
        'tip_doc': request.POST.get('tip_doc', 'V'),
        'cedula': request.POST.get('cedula', '').strip(),
        'nombre_p': request.POST.get('nombre_p', '').strip(),
        'apellido_p': request.POST.get('apellido_p', '').strip(),
        'edad': request.POST.get('edad', '').strip(),
        'f_nac': request.POST.get('f_nac', '').strip(),
        'sexo': request.POST.get('sexo', ''),
        'direccion': request.POST.get('direccion', '').strip(),
        'cod_telef': request.POST.get('cod_telef_p', '0212'),
        'telefono_movil': request.POST.get('telefono_movil_p', '').strip(),
    }

    # Normalizar vacíos
    for k, v in list(datos_paciente.items()):
        if v is None or (isinstance(v, str) and v.strip() == ''):
            datos_paciente[k] = None

    # Validar campos requeridos
    campos_requeridos = ['cedula', 'nombre_p', 'apellido_p', 'f_nac', 'sexo', 'direccion']
    errores = {}
    
    for campo in campos_requeridos:
        if not datos_paciente.get(campo):
            errores[campo] = [f'El campo es obligatorio.']
    
    if errores:
        return JsonResponse({
            'success': False,
            'error': 'Faltan campos obligatorios',
            'field_errors': errores
        })

    # Verificar duplicados
    if Paciente.objects.filter(cedula=datos_paciente['cedula']).exists():
        return JsonResponse({
            'success': False,
            'error': 'Ya existe un paciente con esta cédula',
            'field_errors': {'cedula': ['Ya existe un paciente con esta cédula.']}
        })

# 1. Definimos la función de ayuda para capitalizar nombres propios
    def _cap_initials(value):
        if not value:
            return value
        # Divide por espacios, pone la primera en mayúscula y el resto en minúscula
        parts = [p.strip() for p in value.split() if p.strip()]
        return ' '.join([p.capitalize() for p in parts])

    # 2. Procesamos los nombres antes de crear el objeto
    nombre_cap = _cap_initials(datos_paciente.get('nombre_p', ''))
    apellido_cap = _cap_initials(datos_paciente.get('apellido_p', ''))

    # 3. Preparamos el resto de los valores
    tip_doc_val = datos_paciente.get('tip_doc', 'V')
    cedula_val = datos_paciente.get('cedula', '')
    edad_val = datos_paciente.get('edad', None)
    f_nac_val = datos_paciente.get('f_nac')
    sexo_val = datos_paciente.get('sexo')
    direccion_val = datos_paciente.get('direccion', '')
    cod_telef_val = datos_paciente.get('cod_telef') or '0212'
    telefono_movil_val = datos_paciente.get('telefono_movil')

    # Validar y parsear fecha de nacimiento, calcular edad y limitar rango (5-100 años)
    today = timezone.now().date()
    if not f_nac_val:
        return JsonResponse({
            'success': False,
            'error': 'Fecha de nacimiento es obligatoria.',
            'field_errors': {'f_nac': ['La fecha de nacimiento es obligatoria.']}
        })

    try:
        # Esperamos formato YYYY-MM-DD desde el frontend
        f_nac_date = datetime.strptime(f_nac_val, '%Y-%m-%d').date()
    except Exception:
        return JsonResponse({
            'success': False,
            'error': 'Formato de fecha inválido.',
            'field_errors': {'f_nac': ['Formato de fecha inválido. Use YYYY-MM-DD.']}
        })

    # Calcular edad exacta
    edad_calc = today.year - f_nac_date.year - ((today.month, today.day) < (f_nac_date.month, f_nac_date.day))

    if edad_calc < 5 or edad_calc > 100:
        field_err = {}
        if edad_calc < 5:
            field_err['edad'] = ['El paciente debe tener al menos 5 años de edad.']
        else:
            field_err['edad'] = ['No se permiten pacientes con más de 100 años.']
        return JsonResponse({
            'success': False,
            'error': 'Edad fuera de rango.',
            'field_errors': field_err
        })

    # Usar la edad calculada y la fecha parseada para guardado
    edad_val = str(edad_calc)
    f_nac_val = f_nac_date

    try:
        # 4. Creamos la instancia del Paciente
        paciente = Paciente(
            tip_doc=tip_doc_val,
            cedula=cedula_val,
            nombre_p=nombre_cap,
            apellido_p=apellido_cap,
            edad=edad_val,
            f_nac=f_nac_val,
            sexo=sexo_val,
            direccion=direccion_val,
            cod_telef=cod_telef_val,
            telefono_movil=telefono_movil_val,
            f_sistema=timezone.now().date()
        )
        paciente.save()

        # 5. Obtener médico
        medico = Medico.objects.first()
        if not medico:
            paciente.delete()
            return JsonResponse({'success': False, 'error': 'No hay médicos configurados.'})

        # 6. Crear Cita
        motivo = request.POST.get('motivo', 'Emergencia').strip() or 'Emergencia'
        cita = Cita.objects.create(
            paciente=paciente,
            medico=medico,
            f_cita=timezone.now().date(),
            motiv_c=motivo,
            tension_arterial='Regular'
        )

        # 7. Crear Consulta
        tipo_consulta = request.POST.get('tipo_consulta', 'NC')
        patologia = request.POST.get('patologia', '').strip() or None
        conducta_seguida = request.POST.get('conducta_seguida', '').strip()

        consulta = Consulta.objects.create(
            cita=cita,
            paciente=paciente,
            medico=medico,
            tipo_consulta=tipo_consulta,
            diagnostico=patologia or '',
            tratamiento='',
            conducta_seguida=conducta_seguida,
            patologia_codigo=patologia,
            f_consul=timezone.now().date()
        )

        # 8. Crear Historial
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
        if 'cedula' in msg:
            field_errors['cedula'] = ['Ya existe un paciente con esta cédula.']
        if 'telefono_movil' in msg:
            field_errors['telefono_movil'] = ['El teléfono ya está asignado.']
        return JsonResponse({
            'success': False,
            'error': 'Error de integridad',
            'field_errors': field_errors
        })
    except Exception as e:
        import traceback
        print('ERROR en agregar_consulta_emergencia:', e)
        print(traceback.format_exc())
        return JsonResponse({
            'success': False,
            'error': f'Error interno: {str(e)}'
        }, status=500)
    
class EditarConsulta(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request, p):
        consulta = get_object_or_404(Consulta, id_consulta=p)

        if consulta.cita is None or consulta.cita.paciente is None:
            messages.error(request, 'La consulta no tiene un paciente asignado.')
            return redirect('listar_consultas')

        # CORRECCIÓN: Obtener patologías seleccionadas previamente
        patologias_previas = list(consulta.patologias_list.values_list('patologia_codigo', flat=True))
        
        # Si no hay en el nuevo sistema, usar campo legacy
        if not patologias_previas and consulta.patologia_codigo:
            patologias_previas = [consulta.patologia_codigo]

        # Inicializar el formulario con los datos actuales
        form = ConsultaForm(initial={
            'patologia': consulta.patologia_codigo or '',
            'tipo_consulta': consulta.tipo_consulta or 'NC',
            'conducta_seguida': consulta.conducta_seguida or ''
        }, selected_cita=getattr(consulta.cita, 'id_cita', None))
        
        # Obtener opciones de patologías
        patologias = [label for value, label in get_patologias_opciones() if value]
        
        # Preparar citas_data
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

        # CORRECCIÓN: Pasar flag para bloquear emergencia y patologías previas
        contexto = {
            'form': form, 
            'editar': True, 
            'patologias': patologias, 
            'citas_data': citas_data, 
            'disable_emergency': True,  # Bloquear botón de emergencia
            'patologias_previas': patologias_previas,  # Patologías seleccionadas
            'consulta': consulta  # Pasar consulta completa
        }
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'consulta/agregar_consulta.html', contexto)

    def post(self, request, p):
        consulta = get_object_or_404(Consulta, id_consulta=p)

        # Ignorar cualquier intento de marcar como emergencia al editar
        if str(request.POST.get('es_emergencia', '')).lower() == 'true':
            messages.warning(request, 'No es posible cambiar a emergencia al editar una consulta.')
            return redirect('editar_consulta', p=p)

        # Asegurarnos de que el campo cita incluya la cita actual
        selected_cita_id = getattr(consulta.cita, 'id_cita', None)
        form = ConsultaForm(request.POST, selected_cita=selected_cita_id)

        if form.is_valid():
            # Actualizar campos básicos
            consulta.tipo_consulta = form.cleaned_data.get('tipo_consulta', consulta.tipo_consulta)
            consulta.conducta_seguida = form.cleaned_data.get('conducta_seguida', consulta.conducta_seguida)
            
            # Obtener nuevas patologías seleccionadas
            patologias_seleccionadas = request.POST.getlist('patologias_seleccionadas[]')
            
            # Guardar consulta
            consulta.save()
            
            # CORRECCIÓN: Eliminar patologías anteriores y agregar las nuevas
            consulta.patologias_list.all().delete()
            
            # Guardar nuevas patologías
            if patologias_seleccionadas:
                from .models import ConsultaPatologia
                opciones_patologias = dict(get_patologias_opciones())
                
                for codigo in patologias_seleccionadas:
                    if codigo:
                        nombre_completo = opciones_patologias.get(codigo, codigo)
                        ConsultaPatologia.objects.create(
                            consulta=consulta,
                            patologia_nombre=nombre_completo,
                            patologia_codigo=codigo
                        )
                
                # Actualizar campos legacy
                consulta.diagnostico = ', '.join([opciones_patologias.get(c, c) for c in patologias_seleccionadas])
                consulta.patologia_codigo = patologias_seleccionadas[0]
                consulta.save()
            
            messages.success(request, 'Consulta actualizada exitosamente.')
            return redirect('listar_consultas')
        else:
            # Si hay errores, mantener datos y patologías
            patologias_previas = list(consulta.patologias_list.values_list('patologia_codigo', flat=True))
            if not patologias_previas and consulta.patologia_codigo:
                patologias_previas = [consulta.patologia_codigo]
            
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
            contexto = {
                'form': form, 
                'editar': True, 
                'patologias': patologias, 
                'citas_data': citas_data, 
                'disable_emergency': True,
                'patologias_previas': patologias_previas,
                'consulta': consulta
            }
            contexto = complementarContexto(contexto, request.user)
            return render(request, 'consulta/agregar_consulta.html', contexto)

class VerConsulta(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request, p):
        consulta = get_object_or_404(Consulta, id_consulta=p)
        contexto = {'consulta': consulta}
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'consulta/ver_consulta.html', contexto)

class VerHistorial(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request, p):
        historial = get_object_or_404(Historial, id_historial=p)
        contexto = {'historial': historial}
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'historial/ver_historial.html', contexto)

class ListarMedicos(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request):
        rol = request.session.get('rol')
        q = request.GET.get('q', '').strip()
        
        # CAMBIO: Ordenar por id descendente (más recientes primero)
        # Búsqueda unificada: 'q' puede ser cédula, nombre/apellido o patología/diagnóstico

        medicos = Medico.objects.all().order_by('-id_medico').distinct()
        
        if q:
            medicos = medicos.filter(Q(nombre_med__icontains=q) | Q(apellido_med__icontains=q))
        
        # paginación
        page_size = 10
        paginator = Paginator(medicos, page_size)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        base_q = request.GET.copy()
        if 'page' in base_q:
            base_q.pop('page')
        base_query = base_q.urlencode()

        total_count = paginator.count
        start_index = page_obj.start_index() if total_count else 0
        end_index = page_obj.end_index() if total_count else 0
        current = page_obj.number
        total_pages = paginator.num_pages
        window = 2
        start_page = max(1, current - window)
        end_page = min(total_pages, current + window)
        page_range_display = range(start_page, end_page + 1)

        contexto = {
            'tabla': page_obj,
            'page_obj': page_obj,
            'paginator': paginator,
            'base_query': base_query,
            'q': q,
            'puede_agregar': rol == 'medico',
            'puede_editar': rol == 'medico',
            'puede_eliminar': rol == 'medico',
            'total_count': total_count,
            'start_index': start_index,
            'end_index': end_index,
            'page_range_display': page_range_display,
            'start_page': start_page,
            'end_page': end_page,
            'current_page': current,
            'total_pages': total_pages,
        }
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'medico/listar_medicos.html', contexto)

class AgregarMedico(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request):
        if request.session.get('rol') != 'medico':
            messages.error(request, 'No tienes permiso para acceder a esta función.')
            return redirect('panel')
        form = MedicoForm()
        contexto = {'form': form}
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'medico/agregar_medico.html', contexto)

    def post(self, request):
        form = MedicoForm(request.POST)
        if form.is_valid():
            medico = Medico(
                nombre_med=form.cleaned_data['nombre_med'],
                apellido_med=form.cleaned_data['apellido_med'],
                especialida=form.cleaned_data['especialida'],
                cod_telef=form.cleaned_data['cod_telef'],
                telefono_movil=form.cleaned_data['telefono_movil'],
                direcc_med=form.cleaned_data['direcc_med'],
            )
            medico.save()
            messages.success(request, 'Médico registrado exitosamente.',extra_tags='confir')
            return HttpResponseRedirect('/listar_medicos')
        else:
            contexto = {'form': form}
            contexto = complementarContexto(contexto, request.user)
            return render(request, 'medico/agregar_medico.html', contexto)

# REEMPLAZAR en views.py la clase EditarMedico completa por esta versión corregida:

class EditarMedico(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request, p):
        medico = get_object_or_404(Medico, id_medico=p)
        
        # CORRECCIÓN: Determinar si el teléfono es móvil o casa
        cod_telef_value = medico.cod_telef or ''
        codigos_movil = ['0412', '0422', '0414', '0424', '0416', '0426']
        codigos_casa = ['0212', '0243', '0241', '0251', '0255', '0276']
        
        # Detectar tipo de teléfono
        if cod_telef_value in codigos_movil:
            tipo_telefono = 'movil'
        elif cod_telef_value in codigos_casa:
            tipo_telefono = 'casa'
        else:
            tipo_telefono = 'movil'  # Por defecto
        
        # CORRECCIÓN: Inicializar form con TODOS los datos incluyendo teléfono
        form = MedicoForm(initial={
            'nombre_med': medico.nombre_med,
            'apellido_med': medico.apellido_med,
            'especialida': medico.especialida,
            'cod_telef': cod_telef_value,  # Código de teléfono
            'telefono_movil': medico.telefono_movil or '',  # Número de teléfono
            'direcc_med': medico.direcc_med,
        })
        
        # CORRECCIÓN: Pasar médico completo con todos sus datos al contexto
        contexto = {
            'form': form, 
            'editar': True,
            'medico': medico,  # Pasar objeto médico completo
            'tipo_telefono': tipo_telefono,  # Para marcar el radio button correcto
            'tiene_telefono': bool(medico.telefono_movil),
        }
        contexto = complementarContexto(contexto, request.user)
        return render(request, 'medico/agregar_medico.html', contexto)

    def post(self, request, p):
        medico = get_object_or_404(Medico, id_medico=p)
        form = MedicoForm(request.POST)
        
        if form.is_valid():
            # CORRECCIÓN: Actualizar TODOS los datos incluyendo teléfono
            medico.nombre_med = form.cleaned_data['nombre_med']
            medico.apellido_med = form.cleaned_data['apellido_med']
            medico.especialida = form.cleaned_data['especialida']
            medico.cod_telef = form.cleaned_data['cod_telef']
            medico.telefono_movil = form.cleaned_data['telefono_movil']
            medico.direcc_med = form.cleaned_data['direcc_med']
            
            try:
                medico.save()
                messages.success(request, 'Médico actualizado exitosamente.')
                return HttpResponseRedirect('/listar_medicos')
            except Exception as e:
                messages.error(request, f'Error al actualizar: {str(e)}')
                contexto = {
                    'form': form, 
                    'editar': True, 
                    'medico': medico,
                    'tipo_telefono': request.POST.get('tipo_telefono', 'movil'),
                    'tiene_telefono': bool(medico.telefono_movil),
                }
                contexto = complementarContexto(contexto, request.user)
                return render(request, 'medico/agregar_medico.html', contexto)
        else:
            # Detectar tipo de teléfono del POST
            cod_telef_value = request.POST.get('cod_telef', '')
            codigos_movil = ['0412', '0422', '0414', '0424', '0416', '0426']
            tipo_telefono = 'movil' if cod_telef_value in codigos_movil else 'casa'
            
            contexto = {
                'form': form, 
                'editar': True, 
                'medico': medico,
                'tipo_telefono': tipo_telefono,
                'tiene_telefono': bool(medico.telefono_movil),
            }
            contexto = complementarContexto(contexto, request.user)
            return render(request, 'medico/agregar_medico.html', contexto)

class EliminarMedico(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request, p):
        medico = get_object_or_404(Medico, id_medico=p)
        medico.delete()
        messages.success(request, 'Médico eliminado exitosamente.')
        return redirect('listar_medicos')

class EliminarPaciente(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request, p):
        paciente = get_object_or_404(Paciente, id_paciente=p)
        paciente.delete()
        messages.success(request, 'Paciente eliminado exitosamente.')
        return redirect(reverse('listar_pacientes'))

class EliminarConsulta(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request, p):
        consulta = get_object_or_404(Consulta, id_consulta=p)
        consulta.delete()
        messages.success(request, 'Consulta eliminada exitosamente.')
        return redirect('listar_consultas')

# EliminarMedicamento removed

class EliminarHistorial(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request, p):
        historial = get_object_or_404(Historial, id_historial=p)
        historial.delete()
        messages.success(request, 'Historial eliminado exitosamente.')
        return redirect('listar_historiales') 

class EliminarCita(LoginRequiredMixin, View):
    login_url = '/login'
    redirect_field_name = None

    def get(self, request, p):
        cita = get_object_or_404(Cita, id_cita=p)
        cita.delete()
        messages.success(request, 'Cita eliminada exitosamente.')
        return redirect('listar_citas')

class ValidarUsuario(View):
    def get(self, request):
        nombre_usuario = request.GET.get('nombre_usuario', '').strip()
        existe = Usuario.objects.filter(nombre_usuario=nombre_usuario).exists()
        return JsonResponse({'exists': existe})

def validar_paciente(request):
    if request.method == 'GET':
        cedula = request.GET.get('cedula', None)
        telefono_movil = request.GET.get('telefono_movil', None)
        if cedula and Paciente.objects.filter(cedula=cedula).exists():
            return JsonResponse({'exists': True, 'field': 'cedula'})
        if telefono_movil and Paciente.objects.filter(telefono_movil=telefono_movil).exists():
            return JsonResponse({'exists': True, 'field': 'telefono_movil'})
    return JsonResponse({'exists': False})


def api_cita_paciente(request, id):
    """API endpoint: given a cita id, return basic paciente info as JSON.

    GET /api/cita/<id>/paciente/
    Response: {id, nombre, apellido, cedula, edad, sexo, direccion}
    """
    try:
        cita = Cita.objects.select_related('paciente').get(id_cita=id)
    except Cita.DoesNotExist:
        return JsonResponse({'error': 'Cita no encontrada.'}, status=404)

    paciente = getattr(cita, 'paciente', None)
    if not paciente:
        return JsonResponse({'error': 'Paciente no asignado.'}, status=404)

    data = {
        'id': cita.id_cita,
        'nombre': paciente.nombre_p,
        'apellido': paciente.apellido_p,
        'cedula': paciente.cedula,
        'edad': paciente.edad,
        'sexo': paciente.get_sexo_display() if hasattr(paciente, 'get_sexo_display') else paciente.sexo,
        'direccion': paciente.direccion,
    }
    return JsonResponse(data)


def search_pacientes(request):
    """API endpoint to search pacientes by cedula, nombre or apellido for Select2.

    Returns JSON in Select2 expected format: { results: [{id: ..., text: ...}, ...] }
    """
    q = request.GET.get('q', '').strip()
    results = []
    # Buscar únicamente por cédula: si la consulta es numérica, usar startswith para
    # obtener coincidencias más relevantes; si no es numérica, usar contains por si
    # el usuario copia parte de la cédula con guiones/espacios.
    if q:
        # Buscar exactamente por cédula cuando la consulta es numérica
        if q.isdigit():
            qs = Paciente.objects.filter(cedula__exact=q)
        else:
            qs = Paciente.objects.filter(cedula__icontains=q)
        qs = qs.distinct()[:50]
    else:
        qs = Paciente.objects.all()[:50]

    for p in qs:
        results.append({'id': p.id_paciente, 'text': f"{p.cedula} - {p.nombre_p} {p.apellido_p}"})

    return JsonResponse({'results': results})

def paciente_por_cedula(request):
    """Return paciente basic info by exact cedula."""
    cedula = request.GET.get('cedula', '').strip()
    
    print(f"DEBUG: Buscando cédula: '{cedula}'")  # Debug
    
    # Validar: solo dígitos y entre 7 y 10 caracteres
    if not cedula or not cedula.isdigit():
        print("DEBUG: Cédula vacía o no numérica")
        return JsonResponse({'found': False})
    
    if not (7 <= len(cedula) <= 10):
        print(f"DEBUG: Longitud incorrecta: {len(cedula)}")
        return JsonResponse({'found': False})
    
    try:
        # Buscar el paciente
        paciente = Paciente.objects.get(cedula=cedula)
        print(f"DEBUG: Paciente encontrado: {paciente.nombre_p} {paciente.apellido_p}")
        
        return JsonResponse({
            'found': True,
            'id': paciente.id_paciente,
            'cedula': paciente.cedula,
            'nombre': paciente.nombre_p,
            'apellido': paciente.apellido_p,
            'edad': paciente.edad,
            'sexo': paciente.sexo,
            'direccion': paciente.direccion,
        })
    except Paciente.DoesNotExist:
        print(f"DEBUG: No se encontró paciente con cédula: {cedula}")
        return JsonResponse({'found': False})
    except Exception as e:
        print(f"DEBUG: Error en búsqueda: {str(e)}")
        return JsonResponse({'found': False, 'error': str(e)})

def _render_pdf_with_inline_css(template_path, contexto, filename):
    """
    Helper robusto mejorado: busca archivos CSS y los inyecta correctamente.
    Soporta múltiples estrategias de búsqueda y maneja errores de encoding.
    """
    from pathlib import Path
    import os
    
    # Obtener directorio static/css
    css_dir = Path(settings.BASE_DIR) / 'static' / 'css'
    inline_css = ''
    
    try:
        # Extraer nombre base del template
        tpl_path = Path(template_path)
        base_name = tpl_path.stem  # Ej: 'reporte_morbilidad_general'
        
        # Lista de archivos CSS candidatos en orden de prioridad
        css_candidates = [
            # 1. Nombre exacto del template
            f"{base_name}.css",
            
            # 2. Variantes comunes
            f"reporte_{base_name}.css",
            f"{base_name}_rango.css",
            
            # 3. Archivos específicos según patrón
            "reporte_morbilidad_rango.css",  # Para reportes de morbilidad
            "reporte_morbilidad.css",
            "reporte_pacientes_mes.css",
            "reporte_citas.css",
            "reporte_pacientes.css",
            
            # 4. Fallback genérico
            "reporte_general.css",
        ]
        
        # Buscar el primer archivo CSS que exista
        for css_file in css_candidates:
            css_path = css_dir / css_file
            if css_path.exists():
                try:
                    # Intentar leer con UTF-8
                    inline_css = css_path.read_text(encoding='utf-8')
                    print(f" CSS cargado correctamente: {css_file}")
                    break
                except UnicodeDecodeError:
                    try:
                        # Fallback a latin-1 si UTF-8 falla
                        inline_css = css_path.read_text(encoding='latin-1')
                        print(f" CSS cargado con latin-1: {css_file}")
                        break
                    except Exception as e:
                        print(f" Error leyendo CSS {css_file}: {str(e)}")
                        continue
                except Exception as e:
                    print(f" Error general leyendo CSS {css_file}: {str(e)}")
                    continue
        
        if not inline_css:
            print(f" No se encontró CSS para: {base_name}")
            # CSS básico de emergencia
            inline_css = """
                body { font-family: Arial, sans-serif; margin: 20px; }
                table { width: 100%; border-collapse: collapse; }
                th, td { border: 1px solid #000; padding: 8px; text-align: left; }
                th { background-color: #f0f0f0; font-weight: bold; }
                .encabezado { text-align: center; margin-bottom: 20px; }
            """
    
    except Exception as e:
        print(f" Error general en _render_pdf_with_inline_css: {str(e)}")
        import traceback
        traceback.print_exc()
        inline_css = ""
    
    # Cargar logo del ministerio en base64
    logo_base64 = ""
    try:
        import base64
        logo_path = Path(settings.BASE_DIR) / 'static' / 'images' / 'logo_ministerio.png'
        if logo_path.exists():
            with open(logo_path, 'rb') as logo_file:
                logo_data = base64.b64encode(logo_file.read()).decode('utf-8')
                logo_base64 = f"data:image/png;base64,{logo_data}"
                print(" Logo del ministerio cargado correctamente")
        else:
            print(f" Logo no encontrado en: {logo_path}")
    except Exception as e:
        print(f" Error cargando logo: {str(e)}")
    
    # Inyectar CSS y logo en el contexto
    contexto = dict(contexto or {})
    contexto['inline_css'] = inline_css
    contexto['logo_base64'] = logo_base64
    
    # Renderizar template
    try:
        template = get_template(template_path)
        html = template.render(contexto)
    except Exception as e:
        print(f" Error renderizando template {template_path}: {str(e)}")
        return HttpResponse(f"Error renderizando template: {str(e)}", status=500)
    
    # Generar PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{filename}"'
    
    try:
        pisa_status = pisa.CreatePDF(html, dest=response)
        
        if pisa_status.err:
            print(f" Error generando PDF: {pisa_status.err}")
            # Devolver HTML para debug
            debug_response = HttpResponse(content_type='text/html')
            debug_response.write('<h1>Error generando PDF - Vista previa HTML:</h1>')
            debug_response.write('<pre style="background:#f0f0f0;padding:20px;">')
            debug_response.write(html.replace('<', '&lt;').replace('>', '&gt;'))
            debug_response.write('</pre>')
            debug_response.write('<hr>')
            debug_response.write(html)
            return debug_response
        
        return response
    
    except Exception as e:
        print(f" Error crítico generando PDF: {str(e)}")
        import traceback
        traceback.print_exc()
        return HttpResponse(f"Error generando PDF: {str(e)}", status=500)

from django.conf import settings
from pathlib import Path
from django.template.loader import get_template
from xhtml2pdf import pisa
from django.http import HttpResponse

def pacientes_mes(request):
    año_actual = timezone.now().year
    datos = (
        Consulta.objects.filter(f_consul__year=año_actual)
        .annotate(mes=ExtractMonth('f_consul'))
        .values('mes')
        .annotate(total=Count('cita__paciente', distinct=True))
        .order_by('mes')
    )
    meses = [0] * 12
    for dato in datos:
        if dato['mes']:
            meses[dato['mes'] - 1] = dato['total']
    return JsonResponse({'meses': meses})


def estadisticas(request):
    return render(request, 'consulta/estadisticas.html')

def pacientes_por_mes(request, mes):
    consultas = Consulta.objects.filter(f_consul__month=mes, cita__paciente__isnull=False)
    pacientes = []
    ids_vistos = set()
    for c in consultas:
        paciente = c.cita.paciente
        if paciente and paciente.id_paciente not in ids_vistos:
            pacientes.append({
                'nombre': paciente.nombre_p,
                'apellido': paciente.apellido_p,
                'cedula': paciente.cedula,
            })
            ids_vistos.add(paciente.id_paciente)
    return JsonResponse({'pacientes': pacientes})

@login_required
def reporte_paciente_historial(request, p_id):
    try:
        base_historial = get_object_or_404(
            Historial.objects.select_related('consulta__cita__paciente'),
            id_historial=p_id
        )
    except Exception:
        messages.error(request, "Historial base no encontrado.")
        return redirect('listar_historiales')

    paciente = base_historial.consulta.cita.paciente
    if not paciente:
        messages.error(request, "No se pudo generar el reporte: Paciente no encontrado o vinculado.")
        return redirect('listar_historiales')

    historiales_paciente = Historial.objects.filter(
        consulta__cita__paciente=paciente
    ).select_related('consulta__cita__paciente', 'medico', 'consulta').order_by('consulta__f_consul')

    contexto = {}
    contexto = complementarContexto(contexto, request.user)
    contexto['historiales'] = historiales_paciente
    contexto['paciente'] = paciente

    return _render_pdf_with_inline_css('historial/reporte_paciente_historial.html', contexto, f"Reporte_Historial_{paciente.nombre_p}_{paciente.apellido_p}.pdf")

@login_required
def reporte_pacientes_mes(request, mes):
    """Genera el reporte PDF de pacientes atendidos (consultas) por mes usando helper CSS inline."""
    import calendar
    año_actual = timezone.now().year
    fecha_actual = timezone.now()
    try:
        nombre_mes = calendar.month_name[int(mes)].capitalize()
    except Exception:
        return HttpResponse("Mes inválido", status=400)

    consultas_del_mes = Consulta.objects.filter(
        f_consul__month=mes,
        f_consul__year=año_actual,
        cita__paciente__isnull=False
    ).select_related('cita__paciente', 'cita__medico').order_by('f_consul')

    pacientes_atendidos_data = []
    ids_vistos = set()
    for consulta in consultas_del_mes:
        paciente = consulta.cita.paciente
        if not paciente:
            continue
        pid = getattr(paciente, 'id_paciente', None) or getattr(paciente, 'id', None)
        # evitar duplicados por paciente dentro del mes
        if pid in ids_vistos:
            continue
        ids_vistos.add(pid)
        medico = getattr(consulta.cita, 'medico', None)
        pacientes_atendidos_data.append({
            'nombre': getattr(paciente, 'nombre_p', ''),
            'apellido': getattr(paciente, 'apellido_p', ''),
            'cedula': getattr(paciente, 'cedula', ''),
            'edad': getattr(paciente, 'edad', ''),
            'medico': f"{getattr(medico, 'nombre_med', '')} {getattr(medico, 'apellido_med', '')}".strip() or 'N/A',
            'patologia': consulta.patologia_codigo or 'SIN DIAGNÓSTICO',
            'fecha_consulta': consulta.f_consul,
        })

    total_anual_consultas = Consulta.objects.filter(f_consul__year=año_actual, cita__paciente__isnull=False).count()
    media_anual = round(total_anual_consultas / 12, 2)
    codigo = f"CONSULTA-{nombre_mes.upper()}-{año_actual}"

    contexto = {
        'pacientes': pacientes_atendidos_data,
        'mes': nombre_mes,
        'año': año_actual,
        'media_anual': media_anual,
        'codigo': codigo,
        'fecha_actual': fecha_actual,
    }

    return _render_pdf_with_inline_css('consulta/reporte_pacientes_mes.html', contexto,
                                       f"reporte_pacientes_mes_{mes}.pdf")

def estadisticas_citas(request):
    return render(request, 'cita/estadisticas_citas.html')

def pacientes_mes_cita(request):
    año_actual = timezone.now().year
    citas = (
        Cita.objects.filter(f_cita__year=año_actual)
        .annotate(mes=ExtractMonth('f_cita'))
        .values('mes', 'paciente')
        .distinct()
    )
    consultas = Consulta.objects.filter(f_consul__year=año_actual).values_list('cita__paciente', flat=True).distinct()

    meses = [0] * 12
    pacientes_por_mes = {i: set() for i in range(1, 13)}
    for cita in citas:
        if cita['paciente'] and cita['paciente'] not in consultas:
            pacientes_por_mes[cita['mes']].add(cita['paciente'])
    for mes in range(1, 13):
        meses[mes-1] = len(pacientes_por_mes[mes])
    return JsonResponse({'meses': meses})

@login_required
def reporte_pacientes_mes_cita(request, mes):
    citas = Cita.objects.filter(f_cita__month=mes, paciente__isnull=False)
    consultas = Consulta.objects.filter(f_consul__month=mes).values_list('cita__paciente', flat=True).distinct()
    pacientes = []
    ids_vistos = set()
    for c in citas:
        paciente = c.paciente
        if paciente and paciente.id_paciente not in ids_vistos and paciente.id_paciente not in consultas:
            pacientes.append(paciente)
            ids_vistos.add(paciente.id_paciente)

    total_anual = Cita.objects.filter(f_cita__year=timezone.now().year).count()
    media_anual = round(total_anual / 12, 2)
    contexto = {'pacientes': pacientes, 'mes': mes, 'media_anual': media_anual, 'codigo': 'REF456'}

    return _render_pdf_with_inline_css('cita/reporte_pacientes_mes_cita.html', contexto,
                                       f"reporte_pacientes_mes_cita_{mes}.pdf")
    
@login_required
def reporte_pacientes_cita_pendiente(request, mes):
    año_actual = timezone.now().year
    fecha_actual = timezone.now()
    nombre_mes = calendar.month_name[int(mes)].capitalize()

    citas = Cita.objects.filter(f_cita__month=mes, paciente__isnull=False)
    consultas = Consulta.objects.filter(f_consul__month=mes).values_list('cita__paciente', flat=True).distinct()

    pacientes = []
    ids_vistos = set()
    for c in citas:
        paciente = c.paciente
        if paciente and paciente.id_paciente not in ids_vistos and paciente.id_paciente not in consultas:
            pacientes.append(paciente)
            ids_vistos.add(paciente.id_paciente)

    total_mes_pendiente = len(pacientes)
    media_anual = round(total_mes_pendiente / 12, 2)
    codigo = f"CITA-{nombre_mes.upper()}-{año_actual}"

    contexto = {
        'pacientes': pacientes,
        'mes': nombre_mes,
        'media_anual': media_anual,
        'total_anual': total_mes_pendiente,
        'codigo': codigo,
        'fecha_actual': fecha_actual,
    }

    return _render_pdf_with_inline_css('cita/reporte_pacientes_mes_cita.html', contexto,
                                       f"reporte_pacientes_mes_cita_{nombre_mes.lower()}.pdf")

@login_required
def reporte_pacientes_cita_pendiente_general(request):
    año_actual = timezone.now().year
    fecha_actual = timezone.now()

    citas = Cita.objects.filter(f_cita__year=año_actual, paciente__isnull=False)
    consultas = Consulta.objects.filter(f_consul__year=año_actual).values_list('cita__paciente', flat=True).distinct()

    pacientes = []
    ids_vistos = set()
    for cita in citas:
        paciente = cita.paciente
        if paciente and paciente.id_paciente not in ids_vistos and paciente.id_paciente not in consultas:
            medico = getattr(cita, 'medico', None)
            nombre_med = f"{medico.nombre_med} {medico.apellido_med}" if medico else "No asignado"
            pacientes.append({
                'nombre': paciente.nombre_p,
                'apellido': paciente.apellido_p,
                'tip_doc': paciente.tip_doc,
                'cedula': paciente.cedula,
                'motivo': cita.motiv_c,
                'fecha_cita': cita.f_cita,
                'medico': nombre_med,
            })
            ids_vistos.add(paciente.id_paciente)

    total_pendientes = len(pacientes) 
    media_anual = round(total_pendientes / 12, 2)

    contexto = {
        'pacientes': pacientes,
        'año': año_actual,
        'media_anual': media_anual,
        'total_anual': total_pendientes,
        'codigo': f'CODCIG-{año_actual}',
        'fecha_actual': fecha_actual,
    }

    return _render_pdf_with_inline_css('cita/reporte_pacientes_mes_cita.html', contexto,
                                       "reporte_pacientes_cita_pendiente_general.pdf")


@login_required
def reporte_historiales(request):
    historiales = Historial.objects.all().select_related('consulta', 'medico', 'paciente')
    contexto = {'historiales': historiales}
    return _render_pdf_with_inline_css('historial/reporte_historiales.html', contexto, "reporte_historiales.pdf")

@login_required
def reporte_citas(request):
    """Genera PDF de reporte de citas usando helper (CSS inline)."""
    citas = Cita.objects.all().select_related('paciente', 'medico')
    contexto = {'citas': citas, 'fecha_actual': timezone.now()}
    return _render_pdf_with_inline_css('cita/reporte_citas.html', contexto, "reporte_citas.pdf")

@login_required
def reporte_consultas(request):
    fecha_actual = timezone.now()
    dia = fecha_actual.day
    mes = fecha_actual.month
    anio = fecha_actual.year

    consultas = Consulta.objects.all().select_related('cita__paciente', 'medico')
    contexto = {
        'consultas': consultas,
        'dia': dia,
        'mes': mes,
        'anio': anio,
        'fecha_actual': fecha_actual
    }
    return _render_pdf_with_inline_css('consulta/reporte_consultas.html', contexto, "reporte_consultas.pdf")

@login_required
def reporte_pacientes(request):
    pacientes = Paciente.objects.all()
    return _render_pdf_with_inline_css('paciente/reporte_pacientes.html', {'pacientes': pacientes}, "reporte_pacientes.pdf")


@login_required
def reporte_medicos(request):
    medicos = Medico.objects.all()
    return _render_pdf_with_inline_css('medico/reporte_medicos.html', {'medicos': medicos}, "reporte_medicos.pdf")

def horarios_libres(request):
    medico_id = request.GET.get('medico')
    fecha_str = request.GET.get('fecha')
    fecha = datetime.strptime(fecha_str, "%Y-%m-%d").date()
    dia_semana = fecha.weekday()

    if dia_semana > 4:
        return JsonResponse({'horas_libres': [], 'error': 'No se atiende sábados ni domingos.'})

    horas_libres = []
    hora_inicio = time(8, 0)
    hora_fin = time(18, 0)
    hora_actual = datetime.combine(fecha, hora_inicio)
    fin = datetime.combine(fecha, hora_fin)

    while hora_actual < fin:
        hora = hora_actual.time()
        horas_libres.append(hora.strftime("%H:%M"))
        hora_actual += timedelta(hours=1)

    return JsonResponse({'horas_libres': horas_libres})

def agendar_cita(request):
    fecha = ...
    hora = ...
    medico_id = ...

    if fecha.weekday() > 4:
        raise ValidationError("No se atiende sábados ni domingos.")
    if not (time(8, 0) <= hora < time(18, 0)):
        raise ValidationError("Solo se atiende entre 8:00 y 18:00.")
    if Cita.objects.filter(medico_id=medico_id, f_cita=fecha).exists():
        raise ValidationError("Ya existe una cita para ese médico en esa fecha.")
    
    #Estadísticas Patológicas

@login_required
def estadisticas_patologias(request):
    """Vista principal de estadísticas de patologías"""
    from datetime import date
    contexto = {
        'fecha_actual': date.today(),
    }
    contexto = complementarContexto(contexto, request.user)
    return render(request, 'patologia/estadisticas_patologias.html', contexto)

@login_required
def api_patologias_data(request):
    """API para obtener datos de patologías filtrados por fecha, género y edad"""
    from datetime import datetime, timedelta
    from django.db.models import Q
    from django.utils import timezone
    from django.http import JsonResponse 
    
    def get_age_group(edad):
        try:
            edad = int(edad)
        except (ValueError, TypeError):
            return '60+'
        
        if 5 <= edad <= 9: return '5-9'
        if 10 <= edad <= 14: return '10-14'
        if 15 <= edad <= 19: return '15-19'
        if 20 <= edad <= 24: return '20-24'
        if 25 <= edad <= 44: return '25-44'
        if 45 <= edad <= 59: return '45-59'
        return '60+'

    filter_type = request.GET.get('filter', 'year')
    start_date = request.GET.get('start_date', None)
    end_date = request.GET.get('end_date', None)
    genero_filter = request.GET.get('genero', None)
    edad_min = request.GET.get('edad_min', None)
    edad_max = request.GET.get('edad_max', None)
    
    today = timezone.now().date()
    current_year = today.year
    
    # Intenta obtener el modelo Consulta
    try:
        from .models import Consulta
        consultas = Consulta.objects.all()
    except ImportError:
        return JsonResponse({'error': 'Modelo Consulta no encontrado.'}, status=500)
    
    # --- CORRECCIÓN: Lógica de Filtrado por Fecha ---
    if filter_type == 'today':
        consultas = consultas.filter(f_consul=today)
    elif filter_type == 'week':
        week_ago = today - timedelta(days=7)
        consultas = consultas.filter(f_consul__gte=week_ago, f_consul__lte=today)
    elif filter_type == 'month':
        month_ago = today - timedelta(days=30)
        consultas = consultas.filter(f_consul__gte=month_ago, f_consul__lte=today)
    elif filter_type == 'quarter':
        quarter_ago = today - timedelta(days=90)
        consultas = consultas.filter(f_consul__gte=quarter_ago, f_consul__lte=today)
    elif filter_type == 'custom' and start_date and end_date:
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
            consultas = consultas.filter(f_consul__gte=start, f_consul__lte=end)
        except ValueError:
            # Si hay error, filtrar por año actual
            consultas = consultas.filter(f_consul__year=current_year)
    else:  # 'year' es el filtro por defecto
        # CORRECCIÓN CRÍTICA: Filtrar solo por el año actual (1 enero - 31 diciembre)
        consultas = consultas.filter(f_consul__year=current_year)
        pass 
    
    # Aplicar filtros de género y edad
    if genero_filter and genero_filter != 'todos':
        consultas = consultas.filter(cita__paciente__sexo__istartswith=genero_filter[0])
    
    if edad_min:
        try:
            consultas = consultas.filter(cita__paciente__edad__gte=int(edad_min))
        except ValueError:
            pass
    
    if edad_max:
        try:
            consultas = consultas.filter(cita__paciente__edad__lte=int(edad_max))
        except ValueError:
            pass
    # --------------------------------------------------------------------------
    
    consultas = consultas.select_related('cita__paciente').prefetch_related('patologias_list')
    
    # Estructuras de conteo globales
    pacientes_unicos_global = set()
    patologias_unicas_global = set()
    patologias_count = {}
    pacientes_por_patologia = {} 
    
    pacientes_por_genero = {
        'Masculino': set(), 
        'Femenino': set(), 
    }
    
    for consulta in consultas:
        # 💡 Revisión más robusta de la relación
        try:
            pac = consulta.cita.paciente
        except AttributeError:
            continue # Saltar si la cita o el paciente no existen

        # ... (El resto de la lógica de conteo que ya estaba correcta) ...
        
        # 1. Conteo de pacientes únicos globales
        pacientes_unicos_global.add(pac.id_paciente)
        
        # Clasificar género
        sexo = str(pac.sexo).strip().lower()
        genero_clasificado = None
        
        if sexo.startswith('m'):
            genero_clasificado = 'Masculino'
        elif sexo.startswith('f'):
            genero_clasificado = 'Femenino'
        
        # 2. Conteo de pacientes únicos por género global
        pacientes_por_genero[genero_clasificado].add(pac.id_paciente)
        
        # Obtener patologías (Usando .all() y manejando AttributeError)
        try:
            patologias_consulta = list(consulta.patologias_list.all())
        except AttributeError:
            patologias_consulta = []
            
        # Usar campos legacy si no hay patologías en el nuevo sistema
        if not patologias_consulta and hasattr(consulta, 'patologia_codigo') and consulta.patologia_codigo:
            class TempPatologia:
                def __init__(self, codigo):
                    self.patologia_codigo = codigo
                    self.patologia_nombre = codigo
            
            patologias_consulta = [TempPatologia(consulta.patologia_codigo)]
        
        if not patologias_consulta:
            continue
        
        # 3. Procesamiento por Patología
        for pat_obj in patologias_consulta:
            #  Manejo de atributos: usar getattr para más seguridad
            patologia_codigo = getattr(pat_obj, 'patologia_codigo', None) or getattr(pat_obj, 'patologia_nombre', None)
            
            if not patologia_codigo:
                continue
            
            # Inicializar estructuras para la patología si es la primera vez
            if patologia_codigo not in patologias_count:
                patologias_count[patologia_codigo] = {
                    'count': 0,
                    'pacientes': [],
                    'pacientes_por_genero': {
                        'Masculino': set(), 'Femenino': set()
                    },
                    'por_edad': {
                        '5-9': 0, '10-14': 0, '15-19': 0, '20-24': 0, '25-44': 0, '45-59': 0, '60+': 0
                    }
                }
                pacientes_por_patologia[patologia_codigo] = set()
            
            # Solo contar el paciente una vez por patología
            if pac.id_paciente in pacientes_por_patologia[patologia_codigo]:
                continue
            
            # Lógica de Conteo Único por Patología (ya estaba correcta)
            pacientes_por_patologia[patologia_codigo].add(pac.id_paciente)
            patologias_unicas_global.add(patologia_codigo) 
            patologias_count[patologia_codigo]['count'] += 1
            patologias_count[patologia_codigo]['pacientes_por_genero'][genero_clasificado].add(pac.id_paciente)
            grupo_edad = get_age_group(pac.edad)
            patologias_count[patologia_codigo]['por_edad'][grupo_edad] += 1
            
            # Agregar datos del paciente
            patologias_count[patologia_codigo]['pacientes'].append({
                'id': pac.id_paciente,
                'nombre': pac.nombre_p,
                'apellido': pac.apellido_p,
                'cedula': pac.cedula,
                'edad': pac.edad,
                'sexo': pac.sexo,
                'fecha_consulta': consulta.f_consul.strftime('%Y-%m-%d')
            })

    # --- Preparar Respuesta Final (ya estaba correcta) ---
    chart_data = []
    for patologia_codigo, data in patologias_count.items():
        chart_data.append({
            'codigo': patologia_codigo,
            'count': data['count'], 
            'pacientes': data['pacientes'],
            'por_genero': {
                'Masculino': len(data['pacientes_por_genero']['Masculino']),
                'Femenino': len(data['pacientes_por_genero']['Femenino'])
            },
            'por_edad': data['por_edad'] 
        })
    
    chart_data.sort(key=lambda x: x['count'], reverse=True)
    
    return JsonResponse({
        'data': chart_data,
        'total': len(pacientes_unicos_global),
        'total_patologias_unicas': len(patologias_unicas_global),
        'por_genero': {
            'Masculino': len(pacientes_por_genero['Masculino']),
            'Femenino': len(pacientes_por_genero['Femenino']),
        }
    })


@login_required
def api_patologias_timeline(request):
    """API para obtener datos de evolución temporal de patologías (lineal)."""
    from django.db.models.functions import TruncDay, TruncWeek, TruncMonth
    from datetime import datetime, timedelta, date
    from collections import defaultdict, OrderedDict
    from django.utils import timezone

    # Parámetros
    filter_type = request.GET.get('filter', 'year')
    start_date_str = request.GET.get('start_date', None)
    end_date_str = request.GET.get('end_date', None)
    genero_filter = request.GET.get('genero', 'todos')
    edad_min_filter = request.GET.get('edad_min', None)
    edad_max_filter = request.GET.get('edad_max', None)

    today = timezone.now().date()

    # Rango de fechas según filtro
    try:
        if filter_type == 'custom' and start_date_str and end_date_str:
            start = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        elif filter_type == 'week':
            start = today - timedelta(days=7)
            end = today
        elif filter_type == 'month':
            start = today - timedelta(days=30)
            end = today
        elif filter_type == 'quarter':
            start = today - timedelta(days=90)
            end = today
        else:  # 'year' o fallback
            start = today.replace(month=1, day=1)
            end = today
    except Exception:
        start = today.replace(month=1, day=1)
        end = today
        filter_type = 'year'

    # Determinar unidad de agrupación y formato de etiqueta
    dias = (end - start).days
    if dias <= 1:
        unit = 'day'
        date_format = 'day'
    elif dias <= 31:
        unit = 'day'
        date_format = 'day'
    elif dias <= 90:
        unit = 'week'
        date_format = 'week'
    else:
        unit = 'month'
        date_format = 'month'

    # Generar labels ordenadas según unidad
    labels = []
    if date_format == 'day':
        cur = start
        while cur <= end:
            labels.append(cur.strftime('%Y-%m-%d'))
            cur += timedelta(days=1)
    elif date_format == 'week':
        cur = start - timedelta(days=start.weekday())
        while cur <= end:
            iso_year, iso_week, _ = cur.isocalendar()
            labels.append(f"{iso_year}-W{iso_week:02d}")
            cur += timedelta(days=7)
    else:  # month
        cur = date(start.year, start.month, 1)
        while cur <= end:
            labels.append(cur.strftime('%Y-%m'))
            if cur.month == 12:
                cur = date(cur.year + 1, 1, 1)
            else:
                cur = date(cur.year, cur.month + 1, 1)

    # Consultas en rango
    consultas = Consulta.objects.filter(f_consul__range=(start, end)).select_related('cita__paciente').prefetch_related('patologias_list')

    # Aplicar filtros demográficos
    if genero_filter and genero_filter != 'todos':
        consultas = consultas.filter(cita__paciente__sexo__istartswith=genero_filter[0])
    if edad_min_filter:
        try:
            consultas = consultas.filter(cita__paciente__edad__gte=int(edad_min_filter))
        except ValueError:
            pass
    if edad_max_filter:
        try:
            consultas = consultas.filter(cita__paciente__edad__lte=int(edad_max_filter))
        except ValueError:
            pass

    # Mapa: codigo -> {'nombre': nombre, 'counts': OrderedDict(label->count)}
    patologia_map = {}

    # Inicializar estructura para cada patología según aparezca
    for consulta in consultas:
        if not consulta.cita or not consulta.cita.paciente:
            continue

        patologias_objs = list(consulta.patologias_list.all())
        if not patologias_objs and getattr(consulta, 'patologia_codigo', None):
            class Temp:
                def __init__(self, codigo):
                    self.patologia_codigo = codigo
                    self.patologia_nombre = codigo
            patologias_objs = [Temp(consulta.patologia_codigo)]

        if not patologias_objs:
            continue

        # Determinar key de tiempo según date_format
        if date_format == 'day':
            key = consulta.f_consul.strftime('%Y-%m-%d')
        elif date_format == 'week':
            iy, iw, _ = consulta.f_consul.isocalendar()
            key = f"{iy}-W{iw:02d}"
        else:  # month
            key = consulta.f_consul.strftime('%Y-%m')

        for p in patologias_objs:
            codigo = getattr(p, 'patologia_codigo', None) or getattr(p, 'patologia_nombre', None) or 'SIN_COD'
            nombre = getattr(p, 'patologia_nombre', None) or codigo

            if codigo not in patologia_map:
                patologia_map[codigo] = {
                    'nombre': nombre,
                    'counts': OrderedDict((lbl, 0) for lbl in labels)
                }

            if key in patologia_map[codigo]['counts']:
                patologia_map[codigo]['counts'][key] += 1
            else:
                patologia_map[codigo]['counts'][key] = 1
                if key not in labels:
                    labels.append(key)

    # Asegurar labels ordenadas
    if date_format == 'day':
        labels = sorted(set(labels))
    elif date_format == 'week':
        def week_key(l):
            y, w = l.split('-W')
            return (int(y), int(w))
        labels = sorted(set(labels), key=week_key)
    else:
        labels = sorted(set(labels))

    # Construir datasets
    datasets = []
    for codigo, info in patologia_map.items():
        data_points = [info['counts'].get(lbl, 0) for lbl in labels]
        datasets.append({
            'codigo': codigo,
            'label': f"{info['nombre']} ({codigo})",
            'data': data_points
        })

    return JsonResponse({
        'labels': labels,
        'datasets': datasets,
        'date_format': date_format
    })

from django.db.models.functions import ExtractMonth

@login_required
def api_pacientes_atendidos_data(request):
    """API para obtener datos de pacientes atendidos AGRUPADOS POR MES cuando filter=year"""
    from datetime import datetime, timedelta, date
    from collections import OrderedDict
    
    filter_type = request.GET.get('filter', 'year')
    start_date_str = request.GET.get('start_date', None)
    end_date_str = request.GET.get('end_date', None)

    today = timezone.now().date()
    current_year = today.year

    # ==========================================
    # PASO 1: DETERMINAR RANGO Y FORMATO
    # ==========================================
    
    if filter_type == 'year':
        # PARA AÑO: Rango completo del año y formato MENSUAL
        start_date = date(current_year, 1, 1)
        end_date = date(current_year, 12, 31)
        date_format = 'month'  # ⭐ FORZAR MENSUAL
        
    elif filter_type == 'today':
        start_date = today
        end_date = today
        date_format = 'day'
        
    elif filter_type == 'week':
        start_date = today - timedelta(days=7)
        end_date = today
        date_format = 'day'
        
    elif filter_type == 'month':
        start_date = today - timedelta(days=30)
        end_date = today
        date_format = 'day'
        
    elif filter_type == 'quarter':
        start_date = today - timedelta(days=90)
        end_date = today
        date_format = 'week'
        
    elif filter_type == 'custom' and start_date_str and end_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            dias = (end_date - start_date).days
            
            if dias <= 31:
                date_format = 'day'
            elif dias <= 120:
                date_format = 'week'
            else:
                date_format = 'month'
        except:
            start_date = date(current_year, 1, 1)
            end_date = date(current_year, 12, 31)
            date_format = 'month'
    else:
        # Default: año actual
        start_date = date(current_year, 1, 1)
        end_date = date(current_year, 12, 31)
        date_format = 'month'

    # ==========================================
    # PASO 2: GENERAR LABELS Y KEYS
    # ==========================================
    
    MONTH_NAMES = [
        'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
        'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
    ]
    
    labels = []
    label_keys = []
    
    if date_format == 'month':
        # Generar 12 meses del año
        year = start_date.year
        for month_num in range(1, 13):
            key = f"{year}-{month_num:02d}"
            label = f"{MONTH_NAMES[month_num - 1]} {year}"
            label_keys.append(key)
            labels.append(label)
            
    elif date_format == 'day':
        cur = start_date
        while cur <= end_date:
            key = cur.strftime('%Y-%m-%d')
            label_keys.append(key)
            labels.append(key)
            cur += timedelta(days=1)
            
    elif date_format == 'week':
        cur = start_date - timedelta(days=start_date.weekday())
        seen = set()
        while cur <= end_date:
            iso_year, iso_week, _ = cur.isocalendar()
            key = f"{iso_year}-W{iso_week:02d}"
            if key not in seen:
                label_keys.append(key)
                labels.append(f"Sem {iso_week}/{iso_year}")
                seen.add(key)
            cur += timedelta(days=7)

    # ==========================================
    # PASO 3: OBTENER CONSULTAS
    # ==========================================
    
    consultas = Consulta.objects.filter(
        f_consul__gte=start_date,
        f_consul__lte=end_date,
        cita__paciente__isnull=False
    ).select_related('cita__paciente')

    # Filtros demográficos
    gender = request.GET.get('gender', '').strip()
    if gender and gender.lower() not in ('', 'todos', 'all'):
        g = gender.lower()
        if g.startswith('m'):
            consultas = consultas.filter(cita__paciente__sexo__istartswith='m')
        elif g.startswith('f'):
            consultas = consultas.filter(cita__paciente__sexo__istartswith='f')
        else:
            # "Prefiere no decirlo" u otros valores
            consultas = consultas.exclude(cita__paciente__sexo__istartswith='m').exclude(cita__paciente__sexo__istartswith='f')

    age_min = request.GET.get('age_min', '').strip()
    age_max = request.GET.get('age_max', '').strip()

    def get_edad(paciente):
        try:
            if paciente.edad not in (None, ''):
                return int(str(paciente.edad).strip())
        except:
            pass
        try:
            if paciente.f_nac:
                hoy = today
                return hoy.year - paciente.f_nac.year - ((hoy.month, hoy.day) < (paciente.f_nac.month, paciente.f_nac.day))
        except:
            pass
        return None

    # Aplicar filtros de edad en memoria
    if age_min or age_max:
        try:
            amin = int(age_min) if age_min else None
            amax = int(age_max) if age_max else None
        except:
            amin = amax = None
            
        if amin is not None or amax is not None:
            consultas_filtered = []
            for c in consultas:
                pac = c.cita.paciente if c.cita else None
                if not pac:
                    continue
                edad = get_edad(pac)
                if edad is None:
                    continue
                if amin is not None and edad < amin:
                    continue
                if amax is not None and edad > amax:
                    continue
                consultas_filtered.append(c)
            consultas = consultas_filtered

    # ==========================================
    # PASO 4: AGRUPAR PACIENTES POR PERÍODO
    # ==========================================
    
    pacientes_por_periodo = OrderedDict((k, set()) for k in label_keys)
    
    for consulta in consultas:
        if not consulta.cita or not consulta.cita.paciente:
            continue
            
        paciente = consulta.cita.paciente
        fecha_consulta = consulta.f_consul
        
        # Generar key según el formato
        if date_format == 'month':
            key = fecha_consulta.strftime('%Y-%m')
        elif date_format == 'week':
            iso_year, iso_week, _ = fecha_consulta.isocalendar()
            key = f"{iso_year}-W{iso_week:02d}"
        else:  # day
            key = fecha_consulta.strftime('%Y-%m-%d')
        
        # Agregar paciente único al período
        if key in pacientes_por_periodo:
            pacientes_por_periodo[key].add(paciente.id_paciente)

    # ==========================================
    # PASO 5: PREPARAR RESPUESTA
    # ==========================================
    
    data_counts = [len(pacientes_por_periodo[k]) for k in label_keys]
    
    # Total de pacientes únicos en todo el rango
    all_patients = set()
    for patient_set in pacientes_por_periodo.values():
        all_patients.update(patient_set)
    total_unique = len(all_patients)

    return JsonResponse({
        'labels': labels,
        'data': data_counts,
        'date_format': date_format,
        'total_pacientes': total_unique
    })

@login_required
def api_citas_pendientes_data(request):
    """
    API para datos de pacientes con citas pendientes (agrupado dinámicamente).
    Parámetros: filter (today/week/month/quarter/year/custom), start_date, end_date,
                gender, age_min, age_max.
    Respuesta: { labels: [...], keys: [...], data: [...], date_format: 'day'|'week'|'month', total_pacientes: N }
    """
    from datetime import datetime, timedelta, date
    from collections import OrderedDict
    from django.db.models import Q, DateField, DateTimeField

    # Parámetros
    filter_type = request.GET.get('filter', 'year')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    gender = (request.GET.get('gender') or '').strip()
    age_min = request.GET.get('age_min')
    age_max = request.GET.get('age_max')

    today = timezone.now().date()

    # Rango de fechas — para citas pendientes usamos ventanas hacia el futuro (más útil)
    try:
        if filter_type == 'custom' and start_date and end_date:
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
        elif filter_type == 'today':
            start = today
            end = today
        elif filter_type == 'week':
            start = today
            end = today + timedelta(days=6)       # semana hacia adelante
        elif filter_type == 'month':
            start = today
            end = today + timedelta(days=29)      # 30 días hacia adelante
        elif filter_type == 'quarter':
            start = today
            end = today + timedelta(days=89)      # 90 días hacia adelante
        elif filter_type == 'year':
            start = today.replace(month=1, day=1)
            end = today.replace(month=12, day=31) # todo el año (incluye citas futuras)
        else:
            start = today.replace(month=1, day=1)
            end = today.replace(month=12, day=31)
    except Exception:
        start = today.replace(month=1, day=1)
        end = today.replace(month=12, day=31)
        filter_type = 'year'

    if start > end:
        start, end = end, start

    dias = (end - start).days

    # decidir unidad de agrupación
    if dias <= 31:
        date_format = 'day'
    elif dias <= 120:
        date_format = 'week'
    else:
        date_format = 'month'

    MONTH_NAMES_ES = ['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']

    # detectar campo fecha en Cita (preferir f_cita)
    date_field = None
    for prefer in ('f_cita', 'fecha', 'fecha_cita', 'date'):
        try:
            Cita._meta.get_field(prefer)
            date_field = prefer
            break
        except Exception:
            continue
    if not date_field:
        for f in Cita._meta.get_fields():
            if isinstance(f, (DateField, DateTimeField)):
                date_field = f.name
                break

    # queryset base: citas en rango con paciente
    if not date_field:
        return JsonResponse({'labels': [], 'keys': [], 'data': [], 'date_format': date_format, 'total_pacientes': 0})

    citas_qs = Cita.objects.filter(**{f"{date_field}__range": (start, end)}, paciente__isnull=False).select_related('paciente')

    # excluir citas que ya tengan consulta (atendidas)
    # soporte dual: relación reverse 'consulta' o FK en Consulta
    try:
        # excluir por relación reverse si existe
        citas_qs = citas_qs.filter(consulta__isnull=True)
    except Exception:
        pk_name = Cita._meta.pk.name
        atendidas_ids = Consulta.objects.filter(cita__in=citas_qs).values_list(f'cita__{pk_name}', flat=True)
        if atendidas_ids:
            citas_qs = citas_qs.exclude(**{f'{pk_name}__in': list(set(atendidas_ids))})

    # filtro genero (incluye "Prefiere no decirlo" y variantes)
    if gender and gender.lower() not in ('', 'todos', 'all', 'todo'):
        g = gender.strip().lower()
        if g.startswith('m'):
            citas_qs = citas_qs.filter(paciente__sexo__istartswith='m')
        elif g.startswith('f'):
            citas_qs = citas_qs.filter(paciente__sexo__istartswith='f')
        else:
            tokens = ['prefiere', 'no decir', 'no especific', 'no declara', 'no contesta', 'otro', 'ns', 'sin datos']
            q = Q(paciente__sexo__isnull=True) | Q(paciente__sexo__exact='')
            for t in tokens:
                q |= Q(paciente__sexo__icontains=t)
            citas_qs = citas_qs.filter(q)

    # filtro por edad en memoria (robusto)
    def edad_from_paciente(pac):
        try:
            if hasattr(pac, 'edad') and pac.edad not in (None, ''):
                return int(str(pac.edad).strip())
        except Exception:
            pass
        try:
            if hasattr(pac, 'f_nac') and pac.f_nac:
                nac = pac.f_nac
                hoy = today
                edad_calc = hoy.year - nac.year - ((hoy.month, hoy.day) < (nac.month, nac.day))
                return int(edad_calc)
        except Exception:
            pass
        return None

    if age_min or age_max:
        try:
            amin = int(age_min) if age_min not in (None, '') else None
        except Exception:
            amin = None
        try:
            amax = int(age_max) if age_max not in (None, '') else None
        except Exception:
            amax = None

        citas_list = []
        for c in citas_qs:
            pac = getattr(c, 'paciente', None)
            if not pac:
                continue
            edad_p = edad_from_paciente(pac)
            if edad_p is None:
                continue
            if amin is not None and edad_p < amin:
                continue
            if amax is not None and edad_p > amax:
                continue
            citas_list.append(c)
    else:
        citas_list = list(citas_qs)

    # generar labels/keys
    label_keys = []
    display_labels = []
    if date_format == 'day':
        cur = start
        while cur <= end:
            key = cur.strftime('%Y-%m-%d')
            label_keys.append(key)
            display_labels.append(key)
            cur += timedelta(days=1)
    elif date_format == 'week':
        cur = start - timedelta(days=start.weekday())
        added = set()
        while cur <= end:
            iy, iw, _ = cur.isocalendar()
            key = f"{iy}-W{iw:02d}"
            if key not in added:
                label_keys.append(key)
                display_labels.append(f"Sem {iw}/{iy}")
                added.add(key)
            cur += timedelta(days=7)
    else:
        cur = date(start.year, start.month, 1)
        while cur <= end:
            key = cur.strftime('%Y-%m')
            label_keys.append(key)
            display_labels.append(f"{MONTH_NAMES_ES[cur.month-1]} {cur.year}")
            if cur.month == 12:
                cur = date(cur.year + 1, 1, 1)
            else:
                cur = date(cur.year, cur.month + 1, 1)

    pacientes_por_label = OrderedDict((k, set()) for k in label_keys)

    for c in citas_list:
        pac = getattr(c, 'paciente', None)
        if not pac:
            continue
        fecha_val = getattr(c, date_field, None)
        if not fecha_val:
            continue
        try:
            fdate = fecha_val.date() if hasattr(fecha_val, 'date') else fecha_val
        except Exception:
            fdate = fecha_val

        if date_format == 'day':
            key = fdate.strftime('%Y-%m-%d')
        elif date_format == 'week':
            iy, iw, _ = fdate.isocalendar()
            key = f"{iy}-W{iw:02d}"
        else:
            key = fdate.strftime('%Y-%m')

        pid = getattr(pac, 'id_paciente', getattr(pac, 'pk', None))
        if pid is not None:
            pacientes_por_label.setdefault(key, set()).add(int(pid))

    ordered_keys = list(pacientes_por_label.keys())
    dk_map = dict(zip(label_keys, display_labels))
    ordered_display = [dk_map.get(k, k) for k in ordered_keys]
    data_points = [int(len(pacientes_por_label.get(k, set()))) for k in ordered_keys]
    total_unicos = int(len(set().union(*list(pacientes_por_label.values())))) if pacientes_por_label else 0

    return JsonResponse({
        'labels': ordered_display,
        'keys': ordered_keys,
        'data': data_points,
        'date_format': date_format,
        'total_pacientes': total_unicos
    })

@login_required
def reporte_pacientes_mes(request, mes):
    """Genera el reporte PDF de pacientes atendidos (consultas) por mes."""
    from django.utils import timezone
    from django.template.loader import get_template
    from xhtml2pdf import pisa
    import calendar
    from .models import Consulta # Asegúrate de importar el modelo Consulta

    año_actual = timezone.now().year
    fecha_actual = timezone.now()
    # Para manejar el caso en que el mes sea 0 (aunque con el fix de JS no debería pasar)
    try:
        nombre_mes = calendar.month_name[int(mes)].capitalize()
    except IndexError:
        return HttpResponse("Mes inválido", status=400)

    # 1. Obtener todas las consultas del mes, asegurando que tengan paciente asociado
    consultas_del_mes = Consulta.objects.filter(
        f_consul__month=mes,
        f_consul__year=año_actual,
        cita__paciente__isnull=False
    ).select_related('cita__paciente', 'cita__medico').order_by('f_consul')

    # 2. Preparar los datos (evitando duplicados de pacientes que consultaron más de una vez en el mes)
    pacientes_atendidos_data = []
    ids_vistos = set()
    
    for consulta in consultas_del_mes:
        paciente = consulta.cita.paciente
        # Opcional: Si quieres listar solo la primera consulta del paciente en el mes
        # if paciente.id_paciente in ids_vistos:
        #     continue
        # ids_vistos.add(paciente.id_paciente)
        
        # Recolectar la información solicitada
        pacientes_atendidos_data.append({
            'nombre': paciente.nombre_p,
            'apellido': paciente.apellido_p,
            'tip_doc': paciente.tip_doc,
            'cedula': paciente.cedula,
            'edad': paciente.edad, # Asumiendo que 'edad' está en el modelo Paciente
            'medico': consulta.cita.medico.nombre_m if consulta.cita.medico else 'N/A', # Asumiendo que cita tiene un médico
            'patologia': consulta.patologia_codigo or 'SIN DIAGNÓSTICO',
            'fecha_consulta': consulta.f_consul,
        })

    # 3. Calcular total y media anual (total de consultas)
    total_anual_consultas = Consulta.objects.filter(f_consul__year=año_actual, cita__paciente__isnull=False).count()
    media_anual = round(total_anual_consultas / 12, 2)

    codigo = f"CONSULTA-{nombre_mes.upper()}-{año_actual}"

    # 4. Renderizar y generar PDF
    template = get_template('reporte_pacientes_mes.html')
    html = template.render({
        'pacientes': pacientes_atendidos_data,
        'mes': nombre_mes,
        'año': año_actual,
        'media_anual': media_anual,
        'codigo': codigo,
        'fecha_actual': fecha_actual,
    })

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="reporte_pacientes_atendidos_{nombre_mes.lower()}.pdf"'
    pisa.CreatePDF(html, dest=response)

    return response

@login_required
def reporte_general_pacientes_atendidos(request):
    """Genera el reporte PDF general de pacientes atendidos (consultas) para el año actual."""
    fecha_actual = timezone.now()
    año_actual = fecha_actual.year

    consultas_del_año = Consulta.objects.filter(
        f_consul__year=año_actual,
        cita__paciente__isnull=False
    ).select_related('cita__paciente', 'cita__medico').order_by('f_consul')

    pacientes_atendidos_data = []
    for consulta in consultas_del_año:
        paciente = consulta.cita.paciente
        medico_nombre = 'N/A'
        if consulta.cita and consulta.cita.medico:
            medico_nombre = f"{consulta.cita.medico.nombre_med} {consulta.cita.medico.apellido_med}"
        pacientes_atendidos_data.append({
            'nombre': paciente.nombre_p,
            'apellido': paciente.apellido_p,
            'tip_doc': paciente.tip_doc,
            'cedula': paciente.cedula,
            'edad': getattr(paciente, 'edad', ''),
            'sexo': getattr(paciente, 'sexo', ''),
            'medico': medico_nombre,
            'patologia': consulta.patologia_codigo or 'SIN DIAGNÓSTICO',
            'fecha_consulta': consulta.f_consul,
        })

    total_anual_consultas = consultas_del_año.count()
    codigo = f"CONSULTA-GENERAL-{año_actual}"

    contexto = {
        'pacientes': pacientes_atendidos_data,
        'mes': 'REPORTE GENERAL ANUAL',
        'año': año_actual,
        'media_anual': total_anual_consultas,
        'codigo': codigo,
        'fecha_actual': fecha_actual,
    }

    return _render_pdf_with_inline_css('consulta/reporte_pacientes_mes_general.html', contexto,
                                       f"reporte_pacientes_atendidos_general_{año_actual}.pdf")

    from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.http import HttpResponseRedirect, JsonResponse, HttpResponse
from django.contrib import messages
from .models import Paciente, Consulta, Cita, Historial, Medico, Usuario
from .forms import PacienteForm, ConsultaForm, CitaForm, HistorialForm, MedicoForm, LoginFormulario, UsuarioForm, PerfilForm, cambia_passwordForm
from django.contrib.auth import authenticate, login, logout
from .funciones import complementarContexto, get_patologias_opciones
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.models import User
from datetime import datetime, timedelta, time
from django.core.exceptions import ValidationError
from django.contrib.auth.decorators import login_required
from django.template.loader import get_template
from xhtml2pdf import pisa
from django.db.models import Count, Q
from django.db.models.functions import ExtractMonth
import calendar
from django.core.paginator import Paginator

@login_required
def reporte_morbilidad_general(request):
    """Genera un reporte PDF de morbilidad por patología, sexo y grupo de edad usando helper CSS inline."""
    año_actual = timezone.now().date().year

    consultas = Consulta.objects.filter(f_consul__year=año_actual).select_related('cita__paciente').prefetch_related('patologias_list')

    GRUPOS_EDAD = ['5-9', '10-14', '15-19', '20-24', '25-44', '45-59', '60+']
    totales_por_grupo = {'total_general': set()}
    for g in GRUPOS_EDAD:
        totales_por_grupo[f'M_{g}'] = set()
        totales_por_grupo[f'F_{g}'] = set()

    datos_agrupados = {}
    pacientes_contados_por_patologia = {}

    def get_age_group(edad):
        try:
            e = int(edad)
        except (ValueError, TypeError):
            return '60+'
        if 5 <= e <= 9: return '5-9'
        if 10 <= e <= 14: return '10-14'
        if 15 <= e <= 19: return '15-19'
        if 20 <= e <= 24: return '20-24'
        if 25 <= e <= 44: return '25-44'
        if 45 <= e <= 59: return '45-59'
        return '60+'

    for consulta in consultas:
        if not consulta.cita or not consulta.cita.paciente:
            continue
        paciente = consulta.cita.paciente
        patologias_consulta = list(getattr(consulta, 'patologias_list', []).all()) if hasattr(consulta, 'patologias_list') else []
        if not patologias_consulta and getattr(consulta, 'patologia_codigo', None):
            class TempPat:
                def __init__(self, codigo):
                    self.patologia_codigo = codigo
                    self.patologia_nombre = codigo
            patologias_consulta = [TempPat(consulta.patologia_codigo)]
        if not patologias_consulta:
            continue

        pid = getattr(paciente, 'id_paciente', None) or getattr(paciente, 'id', None)
        sexo_raw = str(getattr(paciente, 'sexo', '')).strip().upper()
        sexo = 'M' if sexo_raw.startswith('M') else ('F' if sexo_raw.startswith('F') else None)
        if not sexo:
            continue
        grupo = get_age_group(getattr(paciente, 'edad', None))

        for pat_obj in patologias_consulta:
            codigo = getattr(pat_obj, 'patologia_codigo', None) or getattr(pat_obj, 'patologia_nombre', None)
            if not codigo:
                continue
            if codigo not in datos_agrupados:
                datos_agrupados[codigo] = {'total': set(), 'M': {g: set() for g in GRUPOS_EDAD}, 'F': {g: set() for g in GRUPOS_EDAD}}
                pacientes_contados_por_patologia[codigo] = set()
            if pid in pacientes_contados_por_patologia[codigo]:
                continue
            pacientes_contados_por_patologia[codigo].add(pid)
            datos_agrupados[codigo]['total'].add(pid)
            if sexo == 'M':
                datos_agrupados[codigo]['M'][grupo].add(pid)
                totales_por_grupo[f'M_{grupo}'].add(pid)
            else:
                datos_agrupados[codigo]['F'][grupo].add(pid)
                totales_por_grupo[f'F_{grupo}'].add(pid)
            totales_por_grupo['total_general'].add(pid)

    opciones_patologias = dict(get_patologias_opciones())
    morbilidad_lista = []
    for patologia, datos in datos_agrupados.items():
        nombre_patologia = opciones_patologias.get(patologia, patologia)
        morbilidad_lista.append({
            'nombre': nombre_patologia,
            'total': len(datos['total']),
            'M': {g: len(datos['M'][g]) for g in GRUPOS_EDAD},
            'F': {g: len(datos['F'][g]) for g in GRUPOS_EDAD},
            'subtotal': len(datos['total']),
        })
    morbilidad_lista.sort(key=lambda x: x['total'], reverse=True)

    totales_convertidos = {'total_general': len(totales_por_grupo['total_general'])}
    for g in GRUPOS_EDAD:
        totales_convertidos[f'M_{g}'] = len(totales_por_grupo[f'M_{g}'])
        totales_convertidos[f'F_{g}'] = len(totales_por_grupo[f'F_{g}'])

    contexto = {
        'morbilidad': morbilidad_lista,
        'grupos_edad': GRUPOS_EDAD,
        'fecha_actual': timezone.now(),
        'año': año_actual,
        'total_general': totales_convertidos['total_general'],
        'totales_por_grupo': totales_convertidos,
        'codigo': f"CONSULTA-GENERAL-{año_actual}"
    }

    return _render_pdf_with_inline_css('patologia/reporte_morbilidad_general.html', contexto,
                                       f"reporte_morbilidad_{año_actual}.pdf")


@login_required
def api_pacientes_cita_data(request):
    """API para obtener datos de pacientes con citas pendientes, filtrados por fecha, género y edad."""
    from datetime import datetime, timedelta
    from django.db.models import Count, Q
    
    filter_type = request.GET.get('filter', 'year')
    start_date = request.GET.get('start_date', None)
    end_date = request.GET.get('end_date', None)
    gender = request.GET.get('gender', None)  # NUEVO
    age_min = request.GET.get('age_min', None)  # NUEVO
    age_max = request.GET.get('age_max', None)  # NUEVO
    
    today = timezone.now().date()
    current_year = today.year
    
    citas_base = Cita.objects.filter(paciente__isnull=False)
    
    # 1. Filtrar citas según el tipo de fecha (usando f_cita)
    if filter_type == 'today':
        citas = citas_base.filter(f_cita=today)
    elif filter_type == 'week':
        week_ago = today - timedelta(days=7)
        citas = citas_base.filter(f_cita__gte=week_ago, f_cita__lte=today)
    elif filter_type == 'month':
        month_ago = today - timedelta(days=30)
        citas = citas_base.filter(f_cita__gte=month_ago, f_cita__lte=today)
    elif filter_type == 'quarter':
        quarter_ago = today - timedelta(days=90)
        citas = citas_base.filter(f_cita__gte=quarter_ago, f_cita__lte=today)
    elif filter_type == 'custom' and start_date and end_date:
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
            citas = citas_base.filter(f_cita__gte=start, f_cita__lte=end)
        except ValueError:
            citas = citas_base.filter(f_cita__year=current_year)
    else:  # year (por defecto)
        citas = citas_base.filter(f_cita__year=current_year)

    # 2. NUEVO: Aplicar filtros demográficos
    if gender:
        citas = citas.filter(paciente__sexo=gender)
    
    if age_min:
        try:
            citas = citas.filter(paciente__edad__gte=int(age_min))
        except ValueError:
            pass
    
    if age_max:
        try:
            citas = citas.filter(paciente__edad__lte=int(age_max))
        except ValueError:
            pass

    # 3. Excluir citas que ya fueron atendidas (tienen una consulta)
    citas_atendidas_ids = Consulta.objects.filter(cita__in=citas).values_list('cita_id', flat=True)
    citas_pendientes = citas.exclude(id_cita__in=citas_atendidas_ids)
    
    # 4. Agrupación por mes para el gráfico de barras
    datos_agrupados = (
        citas_pendientes
        .annotate(mes=ExtractMonth('f_cita'))
        .values('mes')
        .annotate(total=Count('paciente', distinct=True))
        .order_by('mes')
    )
    
    meses_data = [0] * 12
    for dato in datos_agrupados:
        if dato['mes'] and 1 <= dato['mes'] <= 12:
            meses_data[dato['mes'] - 1] = dato['total']

    # 5. Total de pacientes únicos con cita pendiente en el rango
    total_pacientes_unicos = citas_pendientes.values('paciente').distinct().count()

    return JsonResponse({
        'meses': meses_data,
        'total_citas': total_pacientes_unicos,
        'total_pacientes': total_pacientes_unicos  # Compatibilidad
    })

@login_required
def reporte_pacientes_atendidos_rango(request):
    """Genera PDF (con CSS inline) de pacientes atendidos en un rango de fechas."""
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    if not start_date or not end_date:
        return HttpResponse("Debe proporcionar start_date y end_date", status=400)
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    except ValueError:
        return HttpResponse("Formato de fecha inválido. Use YYYY-MM-DD", status=400)

    consultas_rango = Consulta.objects.filter(
        f_consul__gte=start,
        f_consul__lte=end,
        cita__paciente__isnull=False
    ).select_related('cita__paciente', 'cita__medico').order_by('f_consul')

    pacientes_atendidos_data = []
    for consulta in consultas_rango:
        paciente = consulta.cita.paciente
        medico_nombre = 'N/A'
        if consulta.cita and consulta.cita.medico:
            medico_nombre = f"{consulta.cita.medico.nombre_med} {consulta.cita.medico.apellido_med}"
        pacientes_atendidos_data.append({
            'nombre': paciente.nombre_p,
            'apellido': paciente.apellido_p,
            'tip_doc': paciente.tip_doc,
            'cedula': paciente.cedula,
            'edad': getattr(paciente, 'edad', ''),
            'sexo': getattr(paciente, 'sexo', ''),
            'medico': medico_nombre,
            'patologia': consulta.patologia_codigo or 'SIN DIAGNÓSTICO',
            'fecha_consulta': consulta.f_consul,
        })

    total_consultas = consultas_rango.count()
    codigo = f"CONSULTA-RANGO-{start_date}-{end_date}"
    contexto = {
        'pacientes': pacientes_atendidos_data,
        'fecha_inicio': start,
        'fecha_fin': end,
        'total_consultas': total_consultas,
        'codigo': codigo,
        'fecha_actual': timezone.now(),
    }

    # Usar helper que inyecta el CSS inline y genera el PDF (igual que en los demás reportes)
    return _render_pdf_with_inline_css('consulta/reporte_pacientes_rango.html', contexto,
                                       f"reporte_pacientes_atendidos_{start_date}_{end_date}.pdf")

@login_required
def reporte_citas_pendientes_rango(request):
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    if not start_date or not end_date:
        return HttpResponse("Debe proporcionar start_date y end_date", status=400)
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    except ValueError:
        return HttpResponse("Formato de fecha inválido. Use YYYY-MM-DD", status=400)

    citas_rango = Cita.objects.filter(f_cita__gte=start, f_cita__lte=end, paciente__isnull=False)
    citas_atendidas_ids = Consulta.objects.filter(cita__in=citas_rango).values_list('cita_id', flat=True)
    citas_pendientes = citas_rango.exclude(id_cita__in=citas_atendidas_ids)

    pacientes_data = []
    ids_vistos = set()
    for cita in citas_pendientes:
        paciente = cita.paciente
        if paciente and paciente.id_paciente not in ids_vistos:
            medico_nombre = f"{cita.medico.nombre_med} {cita.medico.apellido_med}" if getattr(cita, 'medico', None) else 'No asignado'
            pacientes_data.append({
                'nombre': paciente.nombre_p,
                'apellido': paciente.apellido_p,
                'tip_doc': paciente.tip_doc,
                'cedula': paciente.cedula,
                'motivo': cita.motiv_c,
                'fecha_cita': cita.f_cita,
                'medico': medico_nombre,
            })
            ids_vistos.add(paciente.id_paciente)

    total_citas = len(pacientes_data)
    codigo = f"CITAS-RANGO-{start_date}-{end_date}"
    contexto = {
        'pacientes': pacientes_data,
        'fecha_inicio': start,
        'fecha_fin': end,
        'total_citas': total_citas,
        'codigo': codigo,
        'fecha_actual': timezone.now(),
    }

    return _render_pdf_with_inline_css('cita/reporte_citas_rango.html', contexto,
                                       f"reporte_citas_pendientes_{start_date}_{end_date}.pdf")


@login_required
def reporte_morbilidad_general(request):
    año_actual = timezone.now().date().year
    consultas = Consulta.objects.filter(f_consul__year=año_actual).select_related('cita__paciente').prefetch_related('patologias_list')

    GRUPOS_EDAD = ['5-9', '10-14', '15-19', '20-24', '25-44', '45-59', '60+']
    totales_por_grupo = {'total_general': set()}
    for g in GRUPOS_EDAD:
        totales_por_grupo[f'M_{g}'] = set()
        totales_por_grupo[f'F_{g}'] = set()

    datos_agrupados = {}
    pacientes_contados_por_patologia = {}

    def get_age_group(edad):
        try:
            edad = int(edad)
        except (ValueError, TypeError):
            return '60+'
        if 5 <= edad <= 9: return '5-9'
        if 10 <= edad <= 14: return '10-14'
        if 15 <= edad <= 19: return '15-19'
        if 20 <= edad <= 24: return '20-24'
        if 25 <= edad <= 44: return '25-44'
        if 45 <= edad <= 59: return '45-59'
        return '60+'

    for consulta in consultas:
        if not consulta.cita or not consulta.cita.paciente:
            continue
        paciente = consulta.cita.paciente
        patologias_consulta = list(consulta.patologias_list.all())
        if not patologias_consulta and consulta.patologia_codigo:
            class TempPat:
                def __init__(self, codigo):
                    self.patologia_codigo = codigo
                    self.patologia_nombre = codigo
            patologias_consulta = [TempPat(consulta.patologia_codigo)]
        if not patologias_consulta:
            continue

        for pat_obj in patologias_consulta:
            patologia = getattr(pat_obj, 'patologia_codigo', None) or getattr(pat_obj, 'patologia_nombre', None)
            if not patologia:
                continue
            sexo_raw = str(paciente.sexo).strip().upper()
            if sexo_raw.startswith('M'):
                sexo = 'M'
            elif sexo_raw.startswith('F'):
                sexo = 'F'
            else:
                continue
            grupo = get_age_group(paciente.edad)
            if patologia not in datos_agrupados:
                datos_agrupados[patologia] = {'total': set(), 'M': {g: set() for g in GRUPOS_EDAD}, 'F': {g: set() for g in GRUPOS_EDAD}}
                pacientes_contados_por_patologia[patologia] = set()
            if paciente.id_paciente in pacientes_contados_por_patologia[patologia]:
                continue
            pacientes_contados_por_patologia[patologia].add(paciente.id_paciente)
            datos_agrupados[patologia]['total'].add(paciente.id_paciente)
            if sexo == 'M':
                datos_agrupados[patologia]['M'][grupo].add(paciente.id_paciente)
                totales_por_grupo[f'M_{grupo}'].add(paciente.id_paciente)
            else:
                datos_agrupados[patologia]['F'][grupo].add(paciente.id_paciente)
                totales_por_grupo[f'F_{grupo}'].add(paciente.id_paciente)
            totales_por_grupo['total_general'].add(paciente.id_paciente)

    opciones_patologias = dict(get_patologias_opciones())
    morbilidad_lista = []
    for patologia, datos in datos_agrupados.items():
        nombre_patologia = opciones_patologias.get(patologia, patologia)
        morbilidad_lista.append({
            'nombre': nombre_patologia,
            'total': len(datos['total']),
            'M': {g: len(datos['M'][g]) for g in GRUPOS_EDAD},
            'F': {g: len(datos['F'][g]) for g in GRUPOS_EDAD},
            'subtotal': len(datos['total']),
        })
    morbilidad_lista.sort(key=lambda x: x['total'], reverse=True)

    totales_convertidos = {'total_general': len(totales_por_grupo['total_general'])}
    for g in GRUPOS_EDAD:
        totales_convertidos[f'M_{g}'] = len(totales_por_grupo[f'M_{g}'])
        totales_convertidos[f'F_{g}'] = len(totales_por_grupo[f'F_{g}'])

    contexto = {
        'morbilidad': morbilidad_lista,
        'grupos_edad': GRUPOS_EDAD,
        'fecha_actual': timezone.now(),
        'año': año_actual,
        'total_general': totales_convertidos['total_general'],
        'totales_por_grupo': totales_convertidos,
    }

    return _render_pdf_with_inline_css('patologia/reporte_morbilidad_general.html', contexto,
                                       f"reporte_morbilidad_{año_actual}.pdf")


@login_required
def reporte_morbilidad_rango(request):
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    if not start_date or not end_date:
        return HttpResponse("Debe proporcionar start_date y end_date", status=400)
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    except ValueError:
        return HttpResponse("Formato de fecha inválido. Use YYYY-MM-DD", status=400)

    consultas_rango = Consulta.objects.filter(f_consul__gte=start, f_consul__lte=end, patologia_codigo__isnull=False)
    gender = request.GET.get('gender')
    if gender:
        consultas_rango = consultas_rango.filter(cita__paciente__sexo=gender)
    age_min = request.GET.get('age_min')
    if age_min:
        try:
            consultas_rango = consultas_rango.filter(cita__paciente__edad__gte=int(age_min))
        except ValueError:
            pass
    age_max = request.GET.get('age_max')
    if age_max:
        try:
            consultas_rango = consultas_rango.filter(cita__paciente__edad__lte=int(age_max))
        except ValueError:
            pass

    consultas_rango = consultas_rango.select_related('cita__paciente').order_by('patologia_codigo', 'cita__paciente__sexo')

    GRUPOS_EDAD = ['5-9', '10-14', '15-19', '20-24', '25-44', '45-59', '60+']
    totales_por_grupo = {'total_general': set()}
    for g in GRUPOS_EDAD:
        totales_por_grupo[f'M_{g}'] = set()
        totales_por_grupo[f'F_{g}'] = set()

    datos_agrupados = {}
    pacientes_contados_por_patologia = {}

    def get_age_group(edad):
        try:
            edad = int(edad)
        except (ValueError, TypeError):
            return '60+'
        if 5 <= edad <= 9: return '5-9'
        if 10 <= edad <= 14: return '10-14'
        if 15 <= edad <= 19: return '15-19'
        if 20 <= edad <= 24: return '20-24'
        if 25 <= edad <= 44: return '25-44'
        if 45 <= edad <= 59: return '45-59'
        return '60+'

    for consulta in consultas_rango:
        if not consulta.cita or not consulta.cita.paciente:
            continue
        paciente = consulta.cita.paciente
        patologia = consulta.patologia_codigo
        sexo_raw = str(paciente.sexo).strip().upper()
        if sexo_raw.startswith('M'):
            sexo = 'M'
        elif sexo_raw.startswith('F'):
            sexo = 'F'
        else:
            continue
        grupo = get_age_group(paciente.edad)
        if patologia not in datos_agrupados:
            datos_agrupados[patologia] = {'total': set(), 'M': {g: set() for g in GRUPOS_EDAD}, 'F': {g: set() for g in GRUPOS_EDAD}}
            pacientes_contados_por_patologia[patologia] = set()
        if paciente.id_paciente in pacientes_contados_por_patologia[patologia]:
            continue
        pacientes_contados_por_patologia[patologia].add(paciente.id_paciente)
        datos_agrupados[patologia]['total'].add(paciente.id_paciente)
        if sexo == 'M':
            datos_agrupados[patologia]['M'][grupo].add(paciente.id_paciente)
            totales_por_grupo[f'M_{grupo}'].add(paciente.id_paciente)
        else:
            datos_agrupados[patologia]['F'][grupo].add(paciente.id_paciente)
            totales_por_grupo[f'F_{grupo}'].add(paciente.id_paciente)
        totales_por_grupo['total_general'].add(paciente.id_paciente)

    opciones_patologias = dict(get_patologias_opciones())
    morbilidad_lista = []
    for patologia, datos in datos_agrupados.items():
        nombre_patologia = opciones_patologias.get(patologia, patologia)
        morbilidad_lista.append({
            'nombre': nombre_patologia,
            'total': len(datos['total']),
            'M': {g: len(datos['M'][g]) for g in GRUPOS_EDAD},
            'F': {g: len(datos['F'][g]) for g in GRUPOS_EDAD},
            'subtotal': len(datos['total']),
        })
    morbilidad_lista.sort(key=lambda x: x['total'], reverse=True)

    filtros_info = []
    if gender:
        filtros_info.append(f"Género: {gender}")
    if age_min:
        filtros_info.append(f"Edad mínima: {age_min}")
    if age_max:
        filtros_info.append(f"Edad máxima: {age_max}")

    contexto = {
        'morbilidad': morbilidad_lista,
        'grupos_edad': GRUPOS_EDAD,
        'fecha_actual': timezone.now(),
        'fecha_inicio': start,
        'fecha_fin': end,
        'total_general': len(totales_por_grupo['total_general']),
        'totales_por_grupo': {k: len(v) for k, v in totales_por_grupo.items()},
        'filtros_info': filtros_info,
    }

    return _render_pdf_with_inline_css('patologia/reporte_morbilidad_rango.html', contexto,
                                       f"reporte_morbilidad_rango_{start_date}_{end_date}.pdf")

# views.py - Agregar esta nueva función API

@login_required
def api_buscar_patologias(request):
    """API para buscar patologías por nombre o código"""
    query = request.GET.get('q', '').strip()
    
    opciones_predefinidas = get_patologias_opciones()
    resultados = []
    
    # Buscar en patologías predefinidas
    for codigo, nombre in opciones_predefinidas:
        if codigo and query:
            if query.lower() in nombre.lower() or query.lower() in codigo.lower():
                resultados.append({
                    'id': codigo,
                    'codigo': codigo,
                    'nombre': nombre,
                    'display': f"{codigo} - {nombre}"
                })
        elif not query:  # Si no hay búsqueda, mostrar las primeras 50
            resultados.append({
                'id': codigo,
                'codigo': codigo,
                'nombre': nombre,
                'display': f"{codigo} - {nombre}"
            })
    
    # Limitar resultados
    resultados = resultados[:50]
    
    return JsonResponse({'resultados': resultados})


# Modificar SOLO el método procesar_consulta_normal de AgregarConsulta
def procesar_consulta_normal(self, request):
    form = ConsultaForm(request.POST)
    if form.is_valid():
        cita = form.cleaned_data['cita']
        tipo_consulta = form.cleaned_data.get('tipo_consulta', 'NC')
        conducta_seguida = form.cleaned_data.get('conducta_seguida', '').strip()

        # NUEVO: Obtener patologías seleccionadas
        patologias_seleccionadas = request.POST.getlist('patologias_seleccionadas[]')

        consulta = Consulta(
            cita=cita,
            paciente=cita.paciente,
            medico=cita.medico,
            tipo_consulta=tipo_consulta,
            diagnostico='',
            tratamiento='',
            conducta_seguida=conducta_seguida,
            patologia_codigo='',
            f_consul=timezone.now().date()
        )
        consulta.save()

        # NUEVO: Guardar patologías seleccionadas
        self._guardar_patologias(consulta, patologias_seleccionadas)

        historial = Historial(
            consulta=consulta,
            medico=cita.medico,
            paciente=cita.paciente
        )
        historial.save()

        messages.success(request, 'Consulta registrada exitosamente.', extra_tags='confir')
        return redirect('listar_consultas')
    else:
        patologias = [label for value, label in get_patologias_opciones() if value]
        citas = Cita.objects.select_related('paciente').filter(
            f_cita=timezone.now().date(),
            consulta__isnull=True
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
        return render(request, 'consulta/agregar_consulta.html', contexto)


# Modificar SOLO el método procesar_emergencia de AgregarConsulta
def procesar_emergencia(self, request):
    try:
        print("DEBUG: Iniciando procesar_emergencia")
        
        # Obtener código de teléfono (CORREGIDO)
        cod_telef_p = request.POST.get('cod_telef_p', '').strip()
        
        datos_paciente = {
            'tip_doc': request.POST.get('tip_doc', 'V'),
            'cedula': request.POST.get('cedula', '').strip(),
            'nombre_p': request.POST.get('nombre_p', '').strip(),
            'apellido_p': request.POST.get('apellido_p', '').strip(),
            'edad': request.POST.get('edad', '').strip(),
            'f_nac': request.POST.get('f_nac', '').strip(),
            'sexo': request.POST.get('sexo', ''),
            'direccion': request.POST.get('direccion', '').strip(),
            'cod_telef': cod_telef_p if cod_telef_p else '0212',  # Usar el código recibido
            'telefono_movil': request.POST.get('telefono_movil_p', '').strip(),
        }

        print(f"DEBUG: cod_telef recibido: {cod_telef_p}")
        print(f"DEBUG: telefono_movil recibido: {datos_paciente['telefono_movil']}")

        # Calcular edad si no se envió
        if not datos_paciente.get('edad') and datos_paciente.get('f_nac'):
            try:
                from datetime import date
                y, m, d = datos_paciente['f_nac'].split('-')
                nacimiento = date(int(y), int(m), int(d))
                hoy = date.today()
                edad_calc = hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))
                datos_paciente['edad'] = str(edad_calc)
            except Exception:
                pass

        # Normalizar vacíos a None
        for k, v in list(datos_paciente.items()):
            if v is None or (isinstance(v, str) and v.strip() == ''):
                datos_paciente[k] = None

        # Validar que los campos requeridos tengan valor
        campos_requeridos = ['cedula', 'nombre_p', 'apellido_p', 'f_nac', 'sexo', 'direccion']
        errores_campo = {}
        
        for campo in campos_requeridos:
            if not datos_paciente.get(campo):
                errores_campo[campo] = [f'El campo {campo} es obligatorio.']
        
        if errores_campo:
            return JsonResponse({
                'success': False,
                'error': 'Faltan campos obligatorios',
                'field_errors': errores_campo
            })

        # Verificar duplicados antes de crear
        if Paciente.objects.filter(cedula=datos_paciente['cedula']).exists():
            return JsonResponse({
                'success': False,
                'error': 'Ya existe un paciente con esta cédula',
                'field_errors': {'cedula': ['Ya existe un paciente con esta cédula.']}
            })

        # Crear paciente
        paciente = Paciente(
            tip_doc=datos_paciente['tip_doc'],
            cedula=datos_paciente['cedula'],
            nombre_p=datos_paciente['nombre_p'],
            apellido_p=datos_paciente['apellido_p'],
            edad=datos_paciente.get('edad', '0'),
            f_nac=datos_paciente['f_nac'],
            sexo=datos_paciente['sexo'],
            direccion=datos_paciente['direccion'],
            cod_telef=datos_paciente.get('cod_telef', '0212'),
            telefono_movil=datos_paciente.get('telefono_movil'),
            f_sistema=timezone.now().date()
        )
        
        try:
            paciente.save()
            print(f"DEBUG: Paciente creado con ID: {paciente.id_paciente}")
        except IntegrityError as e:
            msg = str(e)
            field_errors = {}
            if 'cedula' in msg:
                field_errors['cedula'] = ['Ya existe un paciente con esta cédula.']
            if 'telefono_movil' in msg:
                field_errors['telefono_movil'] = ['El número de teléfono ya está asignado.']
            return JsonResponse({
                'success': False,
                'error': 'Error de integridad',
                'field_errors': field_errors
            })

        # Obtener médico
        medico = Medico.objects.first()
        if not medico:
            paciente.delete()
            return JsonResponse({
                'success': False,
                'error': 'No hay médicos configurados en el sistema.'
            })

        # Crear cita
        motivo = request.POST.get('motivo', 'Emergencia').strip()
        if not motivo:
            motivo = 'Emergencia'
            
        cita = Cita.objects.create(
            paciente=paciente,
            medico=medico,
            f_cita=timezone.now().date(),
            motiv_c=motivo,
            tension_arterial="Regular"
        )
        print(f"DEBUG: Cita creada con ID: {cita.id_cita}")

        # Obtener datos de la consulta
        tipo_consulta = request.POST.get('tipo_consulta', 'NC')
        conducta_seguida = request.POST.get('conducta_seguida', '').strip()

        # Obtener patologías seleccionadas
        patologias_seleccionadas = request.POST.getlist('patologias_seleccionadas[]')
        print(f"DEBUG: Patologías seleccionadas en POST: {patologias_seleccionadas}")

        # Crear consulta
        consulta = Consulta.objects.create(
            cita=cita,
            paciente=paciente,
            medico=medico,
            tipo_consulta=tipo_consulta,
            diagnostico='',
            tratamiento='',
            conducta_seguida=conducta_seguida,
            patologia_codigo='',
            f_consul=timezone.now().date()
        )
        print(f"DEBUG: Consulta creada con ID: {consulta.id_consulta}")

        # Guardar patologías
        self._guardar_patologias(consulta, patologias_seleccionadas)

        # Crear historial
        Historial.objects.create(
            consulta=consulta,
            medico=medico,
            paciente=paciente
        )

        return JsonResponse({
            'success': True,
            'redirect_url': '/listar_consultas/'
        })

    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print('ERROR en procesar_emergencia:', e)
        print(tb)
        return JsonResponse({
            'success': False,
            'error': f'Error interno: {str(e)}'
        }, status=500)

# AGREGAR este método a la clase AgregarConsulta
def _guardar_patologias(self, consulta, patologias_codigos):
    """
    Guarda las patologías seleccionadas en ConsultaPatologia.
    patologias_codigos: lista de códigos de patologías
    """
    from .models import ConsultaPatologia
    
    opciones_patologias = dict(get_patologias_opciones())
    patologias_nombres = []
    
    for codigo in patologias_codigos:
        if not codigo:
            continue
        
        nombre_completo = opciones_patologias.get(codigo, codigo)
        
        # Crear registro individual para cada patología
        ConsultaPatologia.objects.create(
            consulta=consulta,
            patologia_nombre=nombre_completo,
            patologia_codigo=codigo
        )
        
        patologias_nombres.append(nombre_completo)
    
    # Actualizar campos legacy en Consulta
    if patologias_nombres:
        consulta.diagnostico = ', '.join(patologias_nombres)
        consulta.patologia_codigo = patologias_codigos[0]  # Primera patología
        consulta.save()

# Agregar estas funciones al final de tu views.py

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
import json

@login_required
def calendario_citas(request):
    """Vista para mostrar el calendario de citas"""
    pacientes = Paciente.objects.all().order_by('nombre_p')
    medicos = Medico.objects.all().order_by('nombre_med')
    
    contexto = {
        'pacientes': pacientes,
        'medicos': medicos,
    }
    contexto = complementarContexto(contexto, request.user)
    return render(request, 'cita/calendario_citas.html', contexto)


@login_required
def api_citas_calendario(request):
    """API para obtener citas en formato FullCalendar"""
    from datetime import datetime
    
    # Obtener parámetros de rango de fechas de FullCalendar
    start = request.GET.get('start')
    end = request.GET.get('end')
    
    # Filtrar citas por rango de fechas si se proporcionan
    if start and end:
        start_date = datetime.fromisoformat(start.replace('Z', '+00:00')).date()
        end_date = datetime.fromisoformat(end.replace('Z', '+00:00')).date()
        citas = Cita.objects.filter(
            f_cita__gte=start_date,
            f_cita__lte=end_date
        ).select_related('paciente', 'medico')
    else:
        citas = Cita.objects.all().select_related('paciente', 'medico')
    
    eventos = []
    for cita in citas:
        # Verificar si la cita tiene consulta asociada
        tiene_consulta = Consulta.objects.filter(cita=cita).exists()
        
        # Color según estado
        if tiene_consulta:
            color = '#28a745'  # Verde - Completada
        else:
            color = '#007bff'  # Azul - Pendiente
        
        evento = {
            'id': cita.id_cita,
            'title': f"{cita.paciente.nombre_p} {cita.paciente.apellido_p}",
            'start': cita.f_cita.isoformat(),
            'color': color,
            'extendedProps': {
                'paciente': f"{cita.paciente.nombre_p} {cita.paciente.apellido_p}",
                'cedula': cita.paciente.cedula,
                'medico': f"Dr(a). {cita.medico.nombre_med} {cita.medico.apellido_med}",
                'motivo': cita.motiv_c,
                'tiene_consulta': tiene_consulta
            }
        }
        eventos.append(evento)
    
    return JsonResponse(eventos, safe=False)


@login_required
def api_cita_detalles(request, cita_id):
    """API para obtener detalles de una cita específica"""
    try:
        cita = Cita.objects.select_related('paciente', 'medico').get(id_cita=cita_id)
        
        datos = {
            'id': cita.id_cita,
            'paciente': f"{cita.paciente.nombre_p} {cita.paciente.apellido_p}",
            'cedula': cita.paciente.cedula,
            'medico': f"Dr(a). {cita.medico.nombre_med} {cita.medico.apellido_med}",
            'fecha': cita.f_cita.strftime('%d/%m/%Y'),
            'motivo': cita.motiv_c,
            'tension_arterial': cita.get_tension_arterial_display(),
        }
        
        # Verificar si tiene consulta
        try:
            consulta = Consulta.objects.get(cita=cita)
            datos['tiene_consulta'] = True
            datos['consulta_id'] = consulta.id_consulta
        except Consulta.DoesNotExist:
            datos['tiene_consulta'] = False
        
        return JsonResponse(datos)
    except Cita.DoesNotExist:
        return JsonResponse({'error': 'Cita no encontrada'}, status=404)


@login_required
@require_http_methods(["POST"])
@csrf_exempt
def api_actualizar_fecha_cita(request, cita_id):
    """API para actualizar la fecha de una cita (drag & drop)"""
    try:
        data = json.loads(request.body)
        nueva_fecha = data.get('nueva_fecha')
        
        if not nueva_fecha:
            return JsonResponse({'success': False, 'error': 'Fecha no proporcionada'})
        
        # Convertir string a date
        from datetime import datetime
        fecha_obj = datetime.fromisoformat(nueva_fecha.replace('Z', '+00:00')).date()
        
        # Validar que sea día laboral (lunes a viernes)
        if fecha_obj.weekday() > 4:
            return JsonResponse({
                'success': False, 
                'error': 'Solo se pueden agendar citas de lunes a viernes'
            })
        
        # Actualizar la cita
        cita = Cita.objects.get(id_cita=cita_id)
        cita.f_cita = fecha_obj
        cita.save()
        
        return JsonResponse({
            'success': True,
            'mensaje': 'Fecha actualizada correctamente'
        })
        
    except Cita.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Cita no encontrada'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


from django.views.decorators.http import require_http_methods

@login_required
@require_http_methods(["POST"])
@csrf_exempt
def agregar_patologia_personalizada(request):
    """API para agregar una nueva patología personalizada"""
    try:
        codigo = request.POST.get('codigo', '').strip().upper()
        nombre = request.POST.get('nombre', '').strip()
        
        if not codigo or not nombre:
            return JsonResponse({
                'success': False,
                'error': 'El código y nombre son obligatorios'
            })
        
        # Validar longitud
        if len(codigo) > 100:
            return JsonResponse({
                'success': False,
                'error': 'El código debe tener máximo 100 caracteres'
            })
        
        if len(nombre) > 500:
            return JsonResponse({
                'success': False,
                'error': 'El nombre debe tener máximo 500 caracteres'
            })
        
        # Verificar si ya existe en patologías predefinidas
        opciones_predefinidas = dict(get_patologias_opciones())
        if codigo in opciones_predefinidas:
            return JsonResponse({
                'success': False,
                'error': 'Este código ya existe en las patologías predefinidas'
            })
        
        # Verificar si ya existe en personalizadas
        from .models import PatologiaPersonalizada
        if PatologiaPersonalizada.objects.filter(codigo=codigo).exists():
            return JsonResponse({
                'success': False,
                'error': 'Este código ya existe en patologías personalizadas'
            })
        
        # Obtener usuario actual
        usuario = None
        if request.user.is_authenticated:
            try:
                usuario = Usuario.objects.get(nombre_usuario=request.user.username)
            except Usuario.DoesNotExist:
                pass
        
        # Crear nueva patología
        nueva_patologia = PatologiaPersonalizada.objects.create(
            codigo=codigo,
            nombre=nombre,
            creado_por=usuario,
            activo=True
        )
        
        return JsonResponse({
            'success': True,
            'patologia': {
                'codigo': nueva_patologia.codigo,
                'nombre': nueva_patologia.nombre,
                'display': f"{nueva_patologia.codigo} - {nueva_patologia.nombre}"
            }
        })
        
    except Exception as e:
        import traceback
        print('ERROR en agregar_patologia_personalizada:', e)
        print(traceback.format_exc())
        return JsonResponse({
            'success': False,
            'error': f'Error al guardar: {str(e)}'
        }, status=500)


@login_required
def api_buscar_patologias(request):
    """API para buscar patologías por nombre o código (ACTUALIZADA)"""
    query = request.GET.get('q', '').strip()
    
    opciones_predefinidas = get_patologias_opciones()
    resultados = []
    
    # Buscar en patologías predefinidas
    for codigo, nombre in opciones_predefinidas:
        if codigo and query:
            if query.lower() in nombre.lower() or query.lower() in codigo.lower():
                resultados.append({
                    'id': codigo,
                    'codigo': codigo,
                    'nombre': nombre,
                    'display': f"{codigo} - {nombre}",
                    'tipo': 'predefinida'
                })
        elif not query:  # Si no hay búsqueda, mostrar las primeras 50
            resultados.append({
                'id': codigo,
                'codigo': codigo,
                'nombre': nombre,
                'display': f"{codigo} - {nombre}",
                'tipo': 'predefinida'
            })
    
    # Limitar resultados
    resultados = resultados[:50]
    
    return JsonResponse({'resultados': resultados})
    

@login_required
def reporte_patologia_individual(request):
    """
    Genera un reporte PDF individual para una patología específica
    con el mismo diseño del reporte de morbilidad general
    
    🔧 RECIBE EL CÓDIGO COMO PARÁMETRO GET (soluciona problemas de caracteres especiales)
    """
    from django.http import HttpResponse, HttpResponseBadRequest
    from datetime import datetime, timedelta
    
    # 🔧 OBTENER CÓDIGO DE PATOLOGÍA DESDE PARÁMETROS GET
    patologia_codigo = request.GET.get('codigo', '').strip()
    
    if not patologia_codigo:
        return HttpResponseBadRequest("Código de patología no proporcionado")
    
    # Obtener parámetros de filtro (los mismos que se usan en estadísticas)
    filter_type = request.GET.get('filter', 'year')
    start_date = request.GET.get('start_date', None)
    end_date = request.GET.get('end_date', None)
    genero_filter = request.GET.get('genero', None)
    edad_min = request.GET.get('edad_min', None)
    edad_max = request.GET.get('edad_max', None)
    
    today = timezone.now().date()
    current_year = today.year
    
    # Filtrar consultas por fecha
    consultas = Consulta.objects.all()
    
    # ============ CALCULAR NÚMERO DE UNIDADES Y TIPO SEGÚN EL FILTRO ============
    numero_unidades = 1  # Por defecto
    tipo_unidad = "mes"  # Por defecto
    etiqueta_media = "Media mensual"  # Por defecto
    
    if filter_type == 'today':
        consultas = consultas.filter(f_consul=today)
        numero_unidades = 1
        tipo_unidad = "día"
        etiqueta_media = "Media de hoy"
    elif filter_type == 'week':
        week_ago = today - timedelta(days=7)
        consultas = consultas.filter(f_consul__gte=week_ago, f_consul__lte=today)
        numero_unidades = 1
        tipo_unidad = "semana"
        etiqueta_media = "Media semanal"
    elif filter_type == 'month':
        month_ago = today - timedelta(days=30)
        consultas = consultas.filter(f_consul__gte=month_ago, f_consul__lte=today)
        numero_unidades = 1
        tipo_unidad = "mes"
        etiqueta_media = "Media mensual"
    elif filter_type == 'quarter':
        quarter_ago = today - timedelta(days=90)
        consultas = consultas.filter(f_consul__gte=quarter_ago, f_consul__lte=today)
        numero_unidades = 3
        tipo_unidad = "mes"
        etiqueta_media = "Media trimestral"
    elif filter_type == 'custom' and start_date and end_date:
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
            consultas = consultas.filter(f_consul__gte=start, f_consul__lte=end)
            
            # Calcular meses entre fechas
            meses_diff = (end.year - start.year) * 12 + (end.month - start.month) + 1
            dias_diff = (end - start).days + 1
            
            # Decidir unidad según duración
            if dias_diff <= 1:
                numero_unidades = 1
                tipo_unidad = "día"
                etiqueta_media = "Media del día"
            elif dias_diff <= 7:
                numero_unidades = 1
                tipo_unidad = "semana"
                etiqueta_media = "Media semanal"
            elif dias_diff <= 31:
                numero_unidades = 1
                tipo_unidad = "mes"
                etiqueta_media = "Media mensual"
            else:
                numero_unidades = max(1, meses_diff)
                tipo_unidad = "mes"
                etiqueta_media = "Media del período"
        except ValueError:
            consultas = consultas.filter(f_consul__year=current_year)
            numero_unidades = 12
            tipo_unidad = "mes"
            etiqueta_media = "Media anual"
    else:  # year
        consultas = consultas.filter(f_consul__year=current_year)
        numero_unidades = 12
        tipo_unidad = "mes"
        etiqueta_media = "Media anual"
    
    # Aplicar filtros demográficos
    if genero_filter and genero_filter != 'todos':
        consultas = consultas.filter(cita__paciente__sexo__istartswith=genero_filter[0])
    
    if edad_min:
        try:
            consultas = consultas.filter(cita__paciente__edad__gte=int(edad_min))
        except ValueError:
            pass
    
    if edad_max:
        try:
            consultas = consultas.filter(cita__paciente__edad__lte=int(edad_max))
        except ValueError:
            pass
    
    consultas = consultas.select_related('cita__paciente').prefetch_related('patologias_list')
    
    # Definir grupos de edad
    GRUPOS_EDAD = ['5-9', '10-14', '15-19', '20-24', '25-44', '45-59', '60+']
    
    def get_age_group(edad):
        try:
            e = int(edad)
        except (ValueError, TypeError):
            return '60+'
        if 5 <= e <= 9: return '5-9'
        if 10 <= e <= 14: return '10-14'
        if 15 <= e <= 19: return '15-19'
        if 20 <= e <= 24: return '20-24'
        if 25 <= e <= 44: return '25-44'
        if 45 <= e <= 59: return '45-59'
        return '60+'
    
    # Inicializar contadores para la patología específica
    datos_patologia = {
        'total': set(),
        'M': {g: set() for g in GRUPOS_EDAD},
        'F': {g: set() for g in GRUPOS_EDAD}
    }
    
    totales_por_grupo = {
        'total_general': set(),
        **{f'M_{g}': set() for g in GRUPOS_EDAD},
        **{f'F_{g}': set() for g in GRUPOS_EDAD}
    }
    
    pacientes_contados = set()
    
    # Procesar consultas
    for consulta in consultas:
        if not consulta.cita or not consulta.cita.paciente:
            continue
        
        paciente = consulta.cita.paciente
        pid = paciente.id_paciente
        
        # Evitar contar el mismo paciente múltiples veces
        if pid in pacientes_contados:
            continue
        
        pacientes_contados.add(pid)
        
        # Determinar sexo
        sexo_raw = str(paciente.sexo).strip().upper()
        if sexo_raw.startswith('M'):
            sexo = 'M'
        elif sexo_raw.startswith('F'):
            sexo = 'F'
        else:
            continue
        
        # Determinar grupo de edad
        grupo = get_age_group(paciente.edad)
        
        # 🎯 SIEMPRE CONTAR EN TOTAL GENERAL (todos los pacientes atendidos)
        totales_por_grupo['total_general'].add(pid)
        totales_por_grupo[f'{sexo}_{grupo}'].add(pid)
        
        # Obtener patologías de la consulta
        patologias_consulta = list(consulta.patologias_list.all())
        
        # Fallback a campos legacy
        if not patologias_consulta and consulta.patologia_codigo:
            class TempPat:
                def __init__(self, codigo):
                    self.patologia_codigo = codigo
                    self.patologia_nombre = codigo
            patologias_consulta = [TempPat(consulta.patologia_codigo)]
        
        if not patologias_consulta:
            continue  # No tiene patologías, pero ya fue contado en total_general
        
        # 🔧 COMPARACIÓN ROBUSTA: Verificar si alguna patología coincide
        tiene_patologia = False
        for pat_obj in patologias_consulta:
            codigo = getattr(pat_obj, 'patologia_codigo', None) or getattr(pat_obj, 'patologia_nombre', None)
            # Comparar ignorando diferencias mínimas
            if codigo and patologia_codigo:
                if codigo.strip() == patologia_codigo.strip():
                    tiene_patologia = True
                    break
        
        # Solo si tiene la patología específica, contarlo en datos_patologia
        if tiene_patologia:
            datos_patologia['total'].add(pid)
            datos_patologia[sexo][grupo].add(pid)
    
    # Obtener nombre completo de la patología
    opciones_patologias = dict(get_patologias_opciones())
    nombre_patologia = opciones_patologias.get(patologia_codigo, patologia_codigo)
    
    # 📊 CALCULAR ESTADÍSTICAS
    total_patologia = len(datos_patologia['total'])
    total_general = len(totales_por_grupo['total_general'])
    
    # Calcular porcentaje (ej: 2 de 8 = 25%)
    porcentaje = 0
    if total_general > 0:
        porcentaje = round((total_patologia / total_general) * 100, 2)
    
    # 🎯 CALCULAR MEDIA TEMPORAL (casos por unidad de tiempo)
    # La media SIEMPRE se divide por el número de unidades de tiempo
    media_valor = round(total_patologia / numero_unidades, 2) if numero_unidades > 0 else total_patologia
    
    # Preparar datos para el template
    morbilidad_lista = [{
        'nombre': nombre_patologia,
        'total': total_patologia,
        'M': {g: len(datos_patologia['M'][g]) for g in GRUPOS_EDAD},
        'F': {g: len(datos_patologia['F'][g]) for g in GRUPOS_EDAD},
        'subtotal': total_patologia,
        'porcentaje': porcentaje,
        'total_general': total_general,
    }]
    
    totales_convertidos = {
        'total_general': len(totales_por_grupo['total_general']),
        **{f'M_{g}': len(totales_por_grupo[f'M_{g}']) for g in GRUPOS_EDAD},
        **{f'F_{g}': len(totales_por_grupo[f'F_{g}']) for g in GRUPOS_EDAD}
    }
    
    # Determinar período para el título
    periodo_texto = ""
    if filter_type == 'today':
        periodo_texto = f"Día {today.strftime('%d/%m/%Y')}"
    elif filter_type == 'week':
        periodo_texto = "Última Semana"
    elif filter_type == 'month':
        periodo_texto = "Último Mes"
    elif filter_type == 'quarter':
        periodo_texto = "Último Trimestre"
    elif filter_type == 'custom' and start_date and end_date:
        periodo_texto = f"{start_date} a {end_date}"
    else:
        periodo_texto = f"Año {current_year}"
    
    # Contexto para el template
    contexto = {
        'morbilidad': morbilidad_lista,
        'grupos_edad': GRUPOS_EDAD,
        'fecha_actual': timezone.now(),
        'año': current_year,
        'mes': periodo_texto,
        'total_general': totales_convertidos['total_general'],
        'totales_por_grupo': totales_convertidos,
        'codigo': f"PAT-{patologia_codigo[:20]}-{current_year}",
        'patologia_individual': True,
        'nombre_patologia': nombre_patologia,
        # 📊 ESTADÍSTICAS DINÁMICAS SEGÚN FILTRO
        'total_patologia': total_patologia,
        'porcentaje_patologia': porcentaje,
        'media_valor': media_valor,
        'etiqueta_media': etiqueta_media,
        'tipo_unidad': tipo_unidad,
        'numero_unidades': numero_unidades,
    }
    
    # Generar PDF usando el helper existente
    # Limpiar nombre de archivo de caracteres problemáticos
    filename_safe = patologia_codigo.replace('/', '-').replace('\\', '-').replace(' ', '_')[:50]
    filename = f"reporte_{filename_safe}_{periodo_texto.replace(' ', '_')}.pdf"
    
    return _render_pdf_with_inline_css(
        'patologia/reporte_morbilidad_p.html',
        contexto,
        filename
    )
