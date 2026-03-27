from django import forms
from django.core.validators import MinValueValidator, EmailValidator
from django.core.exceptions import ValidationError
import re
from datetime import date, datetime, timedelta
from django.utils import timezone
from .models import Paciente, Medico, Historial, Consulta, Cita
from .funciones import get_patologias_opciones
from django.db.models import Q

def validate_ci(value):
    """Validar que la cédula tenga entre 7 y 10 dígitos"""
    if not (7 <= len(value) <= 10):
        raise ValidationError('La cédula debe tener entre 7 y 10 dígitos.')

def validate_nombre(value):
    if not re.match(r"^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s'\-]+$", value):
        raise ValidationError('El nombre solo puede contener letras, espacios, acentos, apóstrofos o guiones.')

def validate_apellido(value):
    if not re.match(r"^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s'\-]+$", value):
        raise ValidationError('El apellido solo puede contener letras, espacios, acentos, apóstrofos o guiones.')

def validate_fecha_nacimiento(value):
    from datetime import date, timedelta
    today = date.today()
    if value > today:
        raise ValidationError('La fecha de nacimiento no puede ser superior a la fecha actual.')
    if value < today - timedelta(days=365*100):
        raise ValidationError('La fecha de nacimiento no puede ser inferior a 100 años de la fecha actual.')
    
    edad = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
    if edad < 5:
        raise ValidationError('El paciente debe tener al menos 5 años de edad.')

def validate_fecha_llegada(value):
    today = date.today()
    if value > today:
        raise ValidationError('La fecha de llegada no puede ser superior a la fecha actual.')

def validate_cedula(value):
    """Validar cédula entre 7 y 10 dígitos numéricos"""
    if not value.isdigit() or not (7 <= len(value) <= 10):
        raise ValidationError('La cédula debe tener entre 7 y 10 dígitos numéricos.')
    
def validate_telefono(value):
    if not isinstance(value, str) or not value.isdigit():
        raise ValidationError('El número de teléfono debe contener solo dígitos.')
    if len(value) != 7:
        raise ValidationError('El número de teléfono debe tener exactamente 7 dígitos.')
    
def validate_edad_minima_form(value):
    """Validar que la edad sea al menos 5 años"""
    try:
        edad = int(value)
        if edad < 5:
            raise ValidationError('El paciente debe tener al menos 5 años de edad.')
    except (ValueError, TypeError):
        raise ValidationError('Edad inválida.')

class LoginFormulario(forms.Form):
    username = forms.CharField(
        label="Nombre de Usuario",
        widget=forms.TextInput(attrs={
            'placeholder': 'Tu nombre de usuario',
            'class': 'form-control underlined',
            'type': 'text',
            'id': 'user'
        })
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Contraseña',
            'class': 'form-control underlined',
            'type': 'password',
            'id': 'password'
        })
    )

    def clean(self):
        cleaned_data = super().clean()
        if 'username' in cleaned_data and isinstance(cleaned_data['username'], str):
            cleaned_data['username'] = cleaned_data['username'].strip()
        if 'password' in cleaned_data and isinstance(cleaned_data['password'], str):
            cleaned_data['password'] = cleaned_data['password'].strip()
        return cleaned_data

# PerfilForm con códigos dinámicos
class PerfilForm(forms.Form):
    nombre_usuario = forms.CharField(
        label="Nombre de Usuario",
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'readonly': True
        })
    )
    name = forms.CharField(
        label="Nombre",
        max_length=255,
        validators=[validate_nombre],
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Nombres de usuario'
        })
    )
    last_name = forms.CharField(
        label="Apellido",
        max_length=255,
        validators=[validate_apellido],
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Apellidos del usuario'
        })
    )

# --- Teléfono de Casa (Coincidiendo con tu Modelo) ---
    cod_telef_casa_p = forms.ChoiceField(
        label="Código Casa",
        required=False,
        choices=[
            ('', '---'),
            ('0212', '0212'),
            ('0243', '0243'),
            ('0241', '0241'),
            ('0251', '0251'),
            ('0255', '0255'),
            ('0276', '0276'),
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    telefono_casa_p = forms.CharField(
        label="Teléfono Casa",
        max_length=7,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '7 dígitos', 'maxlength': '7'})
    )

    # --- Teléfono Móvil (Coincidiendo con tu Modelo) ---
    cod_telef_p = forms.ChoiceField(
        label="Código Móvil",
        required=False,
        choices=[
            ('', '---'),
            ('0412', '0412'),
            ('0422', '0422'),
            ('0414', '0414'),
            ('0424', '0424'),
            ('0416', '0416'),
            ('0426', '0426'),
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    telefono_movil_p = forms.CharField(
        label="Teléfono Móvil",
        max_length=7,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '7 dígitos', 'maxlength': '7'})
    )

    email = forms.EmailField(
        label="Correo Electrónico",
        validators=[EmailValidator()],
        required=False,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Correo electrónico'
        })
    )
    rol = forms.CharField(
        label="Rol",
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'readonly': True
        })
    )
    pregunta1 = forms.CharField(label="Pregunta de seguridad 1 (Postre favorito)", required=False, widget=forms.PasswordInput, error_messages={'required': 'La contraseña es obligatoria.'})
    pregunta2 = forms.CharField(label="Pregunta de seguridad 2 (Pasatiempo favorito)", required=False, widget=forms.PasswordInput, error_messages={'required': 'La contraseña es obligatoria.'})
    pregunta3 = forms.CharField(label="Pregunta de seguridad 3 (Color favorito)", required=False, widget=forms.PasswordInput, error_messages={'required': 'La contraseña es obligatoria.'})

class cambia_passwordForm(forms.Form):
    contraseña = forms.CharField(
        label="Nueva Contraseña",
        min_length=8,
        max_length=8,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Nueva Contraseña (8 caracteres)',
            'maxlength': '8'
        }),
        error_messages={
            'required': 'La contraseña es obligatoria.',
            'min_length': 'La contraseña debe tener exactamente 8 caracteres.',
            'max_length': 'La contraseña debe tener exactamente 8 caracteres.'
        }
    )
    confirmar_contraseña = forms.CharField(
        label="Confirmar Nueva Contraseña",
        min_length=8,
        max_length=8,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirmar Nueva Contraseña (8 caracteres)',
            'maxlength': '8'
        }),
        error_messages={
            'required': 'Por favor confirma la contraseña.',
            'min_length': 'La contraseña debe tener exactamente 8 caracteres.',
            'max_length': 'La contraseña debe tener exactamente 8 caracteres.'
        }
    )
    
    def clean_contraseña(self):
        contraseña = self.cleaned_data.get('contraseña', '')
        if len(contraseña) != 8:
            raise ValidationError('La contraseña debe tener exactamente 8 caracteres.')
        return contraseña
    
    def clean_confirmar_contraseña(self):
        confirmar = self.cleaned_data.get('confirmar_contraseña', '')
        if len(confirmar) != 8:
            raise ValidationError('La contraseña debe tener exactamente 8 caracteres.')
        return confirmar
    
    def clean(self):
        cleaned_data = super().clean()
        contraseña = cleaned_data.get("contraseña")
        confirmar_contraseña = cleaned_data.get("confirmar_contraseña")
        
        if contraseña and confirmar_contraseña:
            if len(contraseña) != 8:
                raise ValidationError("La contraseña debe tener exactamente 8 caracteres.")
            if len(confirmar_contraseña) != 8:
                raise ValidationError("La contraseña de confirmación debe tener exactamente 8 caracteres.")
            if contraseña != confirmar_contraseña:
                raise ValidationError("Las contraseñas no coinciden.")
        
        return cleaned_data

class PacienteForm(forms.Form):
    tip_doc = forms.ChoiceField(
        choices=[('', 'Seleccione el tipo de documento del paciente')] + list(Paciente.TIPO_DOC),
        label="Tipo de Documento",
        widget=forms.Select(attrs={
            'class': 'form-control',
            'placeholder': 'el tipo de documento del paciente'
        })
    )

    cedula = forms.CharField(
        label="Documento de Identidad",
        max_length=10,
        min_length=7,
        validators=[validate_cedula],
        error_messages={'required': 'La cédula es obligatoria.'},
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Cédula (7-10 dígitos)',
        })
    )
    nombre_p = forms.CharField(
        label="Nombre del Paciente",
        max_length=255,
        validators=[validate_nombre],
        error_messages={'required': 'El nombre es obligatorio.'},
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Nombre del paciente'
        })
    )
    apellido_p = forms.CharField(
        label="Apellido del Paciente",
        max_length=255,
        validators=[validate_apellido],
        error_messages={'required': 'El apellido es obligatorio.'},
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Apellido del paciente'
        })
    )

    f_nac = forms.DateField(
        label="Fecha de Nacimiento",
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control', 'onchange': 'calcularEdad(this.value)'}),
        error_messages={'required': 'La fecha de nacimiento es obligatoria.'},
        validators=[validate_fecha_nacimiento]
    )
    edad = forms.CharField(
        label="Edad",
        max_length=3,
        required=False,
        validators=[validate_edad_minima_form],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'readonly': True,
            'id': 'edadInput'
        })
    )
    sexo = forms.ChoiceField(
        choices=[('', 'Seleccione el género del paciente')] + list(Paciente.SEXO_CHOICES),
        label="Sexo",
        widget=forms.Select(attrs={
            'class': 'form-control',
            'placeholder': 'el género del paciente'
        })
    )
    direccion = forms.CharField(
        label="Dirección del Paciente",
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Dirección del paciente',
            'rows': 2
        }),
        error_messages={'required': 'La dirección es obligatoria.'}
    )
    condicion = forms.CharField(
        label="Condición",
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Condición del paciente (opcional)',
            'rows': 2
        })
    )
    # ✅ CORREGIDO: Códigos de MÓVIL
    cod_telef = forms.ChoiceField(
        label="Código de Móvil",
        choices=[
            ('', 'Seleccione el código telefónico'),
            ('0412', '0412'),
            ('0422', '0422'),
            ('0414', '0414'),
            ('0424', '0424'),
            ('0416', '0416'),
            ('0426', '0426')
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    telefono_movil = forms.CharField(
        label="Teléfono Móvil",
        max_length=7,
        required=False,
        validators=[validate_telefono],
        error_messages={'required': 'El teléfono es obligatorio.'},
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Teléfono móvil'
        })
    )
    # ✅ CORREGIDO: Códigos de CASA
    cod_telef_casa = forms.ChoiceField(
        label="Código telefónico (Casa)",
        choices=[
            ('', 'Seleccione el código telefónico casa'),
            ('0212', '0212'),
            ('0243', '0243'),
            ('0241', '0241'),
            ('0251', '0251'),
            ('0255', '0255'),
            ('0276', '0276')
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'cod_telef_casa'})
    )
    telefono_casa = forms.CharField(
        label="Teléfono de casa",
        max_length=7,
        required=False,
        validators=[validate_telefono],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Teléfono de casa',
            'id': 'telefono_casa'
        })
    )

    def clean(self):
        cleaned_data = super().clean()
        for field in ['nombre_p', 'apellido_p', 'direccion']:
            if field in cleaned_data and isinstance(cleaned_data[field], str):
                cleaned_data[field] = cleaned_data[field].strip().title()
        return cleaned_data

# ✅ CORREGIDO: MedicoForm con códigos dinámicos
class MedicoForm(forms.Form):
    nombre_med = forms.CharField(
        label="Nombre del Médico",
        max_length=255,
        validators=[validate_nombre],
        error_messages={'required': 'El nombre es obligatorio.'},
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Nombre del médico'
        })
    )
    apellido_med = forms.CharField(
        label="Apellido del Médico",
        max_length=255,
        validators=[validate_apellido],
        error_messages={'required': 'El apellido es obligatorio.'},
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Apellido del médico'
        })
    )
    especialida = forms.CharField(
        label="Especialidad",
        max_length=255,
        validators=[validate_nombre],
        error_messages={'required': 'La especialidad es obligatoria.'},
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Especialidad'
        })
    )
    # ✅ CORREGIDO: Acepta códigos móviles Y de casa
    cod_telef = forms.ChoiceField(
        label="Código telefónico",
        choices=[
            ('', 'Seleccione código'),
            # Códigos móviles
            ('0412', '0412'),
            ('0422', '0422'),
            ('0414', '0414'),
            ('0424', '0424'),
            ('0416', '0416'),
            ('0426', '0426'),
            # Códigos de casa
            ('0212', '0212'),
            ('0243', '0243'),
            ('0241', '0241'),
            ('0251', '0251'),
            ('0255', '0255'),
            ('0276', '0276')
        ],
        error_messages={'required': 'El código es obligatorio.'},
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    telefono_movil = forms.CharField(
        label="Teléfono",
        max_length=7,
        required=False,
        validators=[validate_telefono],
        error_messages={'required': 'El teléfono es obligatorio.'},
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Teléfono'
        })
    )
    direcc_med = forms.CharField(
        label="Dirección del Médico",
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Dirección del médico',
            'rows': 2
        }),
        error_messages={'required': 'La dirección es obligatoria.'}
    )

    def clean(self):
        cleaned_data = super().clean()
        for field in ['nombre_med', 'apellido_med', 'especialida', 'direcc_med']:
            if field in cleaned_data and isinstance(cleaned_data[field], str):
                cleaned_data[field] = cleaned_data[field].strip().title()
        return cleaned_data

class ConsultaForm(forms.Form):
    def __init__(self, *args, **kwargs):
        # extra kwarg opcional: selected_cita (id de cita que queremos incluir en queryset)
        selected_cita = kwargs.pop('selected_cita', None)
        super(ConsultaForm, self).__init__(*args, **kwargs)
        fecha_actual = datetime.now().date()

        # construir queryset estándar (citas del día)
        qs = Cita.objects.filter(f_cita=fecha_actual)

        # si se pasó selected_cita, incluirla para que el campo muestre el valor actual al editar
        if selected_cita:
            try:
                qs = Cita.objects.filter(Q(f_cita=fecha_actual) | Q(id_cita=selected_cita))
            except Exception:
                qs = Cita.objects.filter(f_cita=fecha_actual)

        self.fields['cita'] = forms.ModelChoiceField(
            queryset=qs,
            error_messages={'required': 'La cita es obligatoria.'},
            label="Cita",
            widget=forms.Select(attrs={'class': 'form-control', 'id': 'cita_select'})
        )

    tipo_consulta = forms.ChoiceField(
        choices=[('NC', 'NC'), ('REC', 'REC')],
        label="Tipo de Consulta",
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        initial='NC'
    )
    conducta_seguida = forms.CharField(
        label="Conducta Seguida",
        required=True,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Ingrese la conducta seguida'
        })
    )

    patologia = forms.CharField(
        label="Patología/Código",
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'list': 'patologias_list',
            'autocomplete': 'off',
            'placeholder': 'Buscar o escribir patología/código'
        })
    )

    def clean(self):
        cleaned_data = super().clean()
        return cleaned_data

class CitaForm(forms.Form):
    paciente = forms.ModelChoiceField(
        queryset=Paciente.objects.all(),
        error_messages={'required': 'El paciente es obligatorio.'},
        label="Paciente",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    medico = forms.ModelChoiceField(
        queryset=Medico.objects.all(),
        error_messages={'required': 'El médico es obligatorio.'},
        label="Médico",
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    f_cita = forms.DateField(
        label="Fecha de la Cita",
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        }),
        error_messages={
            'required': 'La fecha de la cita es obligatoria.',
            'invalid': 'Por favor, ingrese una fecha válida.'
        },
        initial=timezone.localdate
    )
    motiv_c = forms.CharField(
        label="Motivo de la Cita",
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Motivo de la cita',
            'rows': 2
        }),
        error_messages={'required': 'El motivo es obligatorio.'}
    )

    def clean(self):
        cleaned_data = super().clean()
        fecha = cleaned_data.get('f_cita')
        paciente = cleaned_data.get('paciente')

        if fecha:
            if isinstance(fecha, datetime):
                fecha = fecha.date()
            
            today = timezone.localdate()

            if fecha.weekday() > 4:
                self.add_error('f_cita', 'Solo se atiende de lunes a viernes.')

            if fecha < today:
                self.add_error('f_cita', 'La fecha de la cita no puede ser anterior a la fecha actual.')

        if fecha and paciente:
            existing_cita = Cita.objects.filter(paciente=paciente, f_cita=fecha).first()
            if existing_cita:
                self.add_error('f_cita', f'Ya existe una cita para {paciente} en esta fecha.')

        if 'motiv_c' in cleaned_data and isinstance(cleaned_data['motiv_c'], str):
            cleaned_data['motiv_c'] = cleaned_data['motiv_c'].strip()

        return cleaned_data

class HistorialForm(forms.Form):
    consulta = forms.ModelChoiceField(
        queryset=Consulta.objects.all(),
        error_messages={'required': 'La consulta es obligatoria.'},
        label="Consulta"
    )
    medico = forms.ModelChoiceField(
        queryset=Medico.objects.all(),
        error_messages={'required': 'El médico es obligatorio.'},
        label="Médico"
    )
    paciente = forms.ModelChoiceField(
        queryset=Paciente.objects.all(),
        error_messages={'required': 'El paciente es obligatorio.'},
        label="Paciente"
    )

class UsuarioForm(forms.Form):
    nombre_usuario = forms.CharField(
        label="Nombre de Usuario",
        max_length=255,
        error_messages={'required': 'El nombre de usuario es obligatorio.'}
    )
    contraseña = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput,
        error_messages={'required': 'La contraseña es obligatoria.'}
    )

    def clean(self):
        cleaned_data = super().clean()
        if 'nombre_usuario' in cleaned_data and isinstance(cleaned_data['nombre_usuario'], str):
            cleaned_data['nombre_usuario'] = cleaned_data['nombre_usuario'].strip()
        if 'contraseña' in cleaned_data and isinstance(cleaned_data['contraseña'], str):
            cleaned_data['contraseña'] = cleaned_data['contraseña'].strip()
        return cleaned_data