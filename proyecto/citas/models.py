from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator, EmailValidator
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
import re

def validate_ci(value):
    """Validar que la cédula tenga entre 7 y 10 dígitos"""
    if not (7 <= len(value) <= 10):
        raise ValidationError(_('La cédula debe tener entre 7 y 10 dígitos.'))
    
def validate_edad_minima(value):
    """Validar que el paciente tenga al menos 5 años"""
    try:
        edad = int(value)
        if edad < 5:
            raise ValidationError(_('El paciente debe tener al menos 5 años de edad.'))
    except (ValueError, TypeError):
        raise ValidationError(_('Edad inválida.'))

def validate_telefono(value):
    if len(value) != 7:
        raise ValidationError(_('El número de teléfono debe tener exactamente 7 dígitos.'))

def validate_nombre(value):
    if not re.match(r"^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s'\-]+$", value):
        raise ValidationError(_('El nombre solo puede contener letras, espacios, acentos, apóstrofos o guiones.'))
    
def validate_apellido(value):
    if not re.match(r"^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s'\-]+$", value):
        raise ValidationError(_('El apellido solo puede contener letras, espacios, acentos, apóstrofos o guiones.'))
    
# Modelo de Paciente

class Paciente(models.Model):
    TIPO_DOC = [
        ('V', 'V'),
        ('J', 'J'),
        ('E', 'E'),
        ('PN', 'PN'),
    ]
    tip_doc = models.CharField(max_length=4, choices=TIPO_DOC, default='V', verbose_name=("Tipo Documento"))
    cedula = models.CharField(max_length=10, unique=True, verbose_name='Cédula', validators=[validate_ci])
    id_paciente = models.AutoField(primary_key=True)
    nombre_p = models.CharField(max_length=255, validators=[validate_nombre])
    apellido_p = models.CharField(max_length=255, validators=[validate_apellido])
    edad = models.CharField(max_length=3, verbose_name=("Edad"), validators=[validate_edad_minima])
    f_nac = models.DateField()
    SEXO_CHOICES = [
        ('Masculino', 'Masculino'),
        ('Femenino', 'Femenino'),
    ]
    sexo = models.CharField(max_length=20, choices=SEXO_CHOICES, blank=True, null=True)
    direccion = models.TextField()
    TIPO_TELF = [
        ('0412', '0412'),
        ('0422', '0422'),
        ('0414', '0414'),
        ('0424', '0424'),
        ('0416', '0416'),
        ('0426', '0426'),
    ]
    TIPO_TELF_CASA = [
        ('0212', '0212'),
        ('0243', '0243'),
        ('0241', '0241'),
        ('0251', '0251'),
        ('0255', '0255'),
        ('0276', '0276'),
    ]
    cod_telef = models.CharField(max_length=4, choices=TIPO_TELF, default='0412', verbose_name=("Código Telefónico"))
    telefono_movil = models.CharField(max_length=7, unique=True, verbose_name=('Teléfono móvil'), blank=True, null=True)
    cod_telef_casa = models.CharField(max_length=4, choices=TIPO_TELF_CASA, default='0212', verbose_name=("Código Telefónico Casa"), blank=True, null=True)
    telefono_casa = models.CharField(max_length=7, verbose_name=('Teléfono casa'), blank=True, null=True)
    condicion = models.TextField(blank=True, null=True, verbose_name=('Condición'))
    f_sistema = models.DateField()

    def __str__(self):
        return f"{self.nombre_p} {self.apellido_p}"
    
# Modelo de Médico

class Medico(models.Model):
    id_medico = models.AutoField(primary_key=True)
    nombre_med = models.CharField(max_length=255, validators=[validate_nombre])
    apellido_med = models.CharField(max_length=255, validators=[validate_apellido])
    especialida = models.CharField(max_length=255, default='', validators=[validate_nombre])
    TIPO_TELF = [
        ('0412', '0412'),
        ('0422', '0422'),
        ('0414', '0414'),
        ('0424', '0424'),
        ('0416', '0416'),
        ('0426', '0426'),
    ]
    cod_telef = models.CharField(max_length=4, choices=TIPO_TELF, default='0412', verbose_name=_("Código Telefónico"))
    telefono_movil = models.CharField(max_length=7, verbose_name=('Teléfono móvil'), blank=True, null=True)
    direcc_med = models.TextField()

    def __str__(self):
        return f"{self.nombre_med} {self.apellido_med}"
    
# Modelo de Cita Médica

class Cita(models.Model):
    id_cita = models.AutoField(primary_key=True)
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE)
    medico = models.ForeignKey(Medico, on_delete=models.CASCADE)
    TENSION_CHOICES = [
        ('Baja', 'Baja'),
        ('Regular', 'Regular'),
        ('Alta', 'Alta'),
    ]
    tension_arterial = models.CharField(max_length=10, choices=TENSION_CHOICES)
    f_cita = models.DateField()
    motiv_c = models.TextField()

    def __str__(self):
        return f"Cita {self.id_cita} - {self.paciente} - {self.medico}"
    
# Modelo de Consulta Médica
    
class Consulta(models.Model):
    TIPO_CONSULTA_CHOICES = [
        ('NC', 'NC'),
        ('REC', 'REC'),
    ]
    
    id_consulta = models.AutoField(primary_key=True)
    cita = models.ForeignKey(Cita, on_delete=models.CASCADE, null=True, blank=True)
    medico = models.ForeignKey(Medico, null=True, blank=True, on_delete=models.SET_NULL)
    paciente = models.ForeignKey(Paciente, null=True, blank=True, on_delete=models.CASCADE)
    tipo_consulta = models.CharField(max_length=3, choices=TIPO_CONSULTA_CHOICES, default='NC')
    diagnostico = models.TextField(default='', blank=True)
    tratamiento = models.TextField(default='', blank=True)
    conducta_seguida = models.TextField(max_length=500, blank=True, null=True, verbose_name='Conducta / Plan de Seguimiento', default='')
    patologia_codigo = models.CharField(max_length=255, blank=True, null=True)
    f_consul = models.DateField()

    def __str__(self):
        if self.cita and self.cita.paciente:
            return f'Consulta de {self.cita.paciente.nombre_p} {self.cita.paciente.apellido_p} - {self.f_consul.strftime("%d/%m/%Y")}'
        return f'Consulta sin paciente - {self.f_consul.strftime("%d/%m/%Y")}'
    
# Modelo para almacenar patologías asociadas a una consulta
    
class ConsultaPatologia(models.Model):
    consulta = models.ForeignKey(Consulta, on_delete=models.CASCADE, related_name='patologias_list')
    patologia_nombre = models.CharField(max_length=255)
    patologia_codigo = models.CharField(max_length=100, blank=True, null=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Patología de Consulta'
        verbose_name_plural = 'Patologías de Consultas'
        ordering = ['fecha_registro']
    
    def __str__(self):
        return f"{self.consulta.id_consulta} - {self.patologia_nombre}"
    
# Modelo de Historial Médico

class Historial(models.Model):
    id_historial = models.AutoField(primary_key=True)
    consulta = models.ForeignKey(Consulta, on_delete=models.CASCADE)
    medico = models.ForeignKey(Medico, on_delete=models.CASCADE)
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE, related_name='historiales')
    
    def __str__(self):
        return f"Historial {self.id_historial} - {self.paciente}"

# Modelo de Usuario

class Usuario(models.Model):
    id_usuarios = models.AutoField(primary_key=True)
    nombre_usuario = models.CharField(max_length=255)
    contraseña = models.CharField(max_length=255)
    name = models.CharField(max_length=255, validators=[validate_nombre])
    last_name = models.CharField(max_length=255, validators=[validate_apellido])
    TIPO_TELF = [
        ('0412', '0412'),
        ('0422', '0422'),
        ('0414', '0414'),
        ('0424', '0424'),
        ('0416', '0416'),
        ('0426', '0426'),
    ]
    TIPO_TELF_CASA = [
        ('0212', '0212'),
        ('0243', '0243'),
        ('0241', '0241'),
        ('0251', '0251'),
        ('0255', '0255'),
        ('0276', '0276'),
    ]
    cod_telef_p = models.CharField(max_length=4, choices=TIPO_TELF, default='0412', verbose_name=_("Código Telefónico"))
    telefono_movil_p = models.CharField(max_length=7, verbose_name=('Teléfono móvil'), blank=True, null=True)
    cod_telef_casa_p = models.CharField(max_length=4, choices=TIPO_TELF_CASA, default='0212', verbose_name=("Código Telefónico Casa"), blank=True, null=True)
    telefono_casa_p = models.CharField(max_length=7, verbose_name=('Teléfono casa'), blank=True, null=True)
    email = models.EmailField(validators=[EmailValidator])
    ROL = [
        ('enfermera', 'Enfermera'), 
        ('medico', 'Médico Coordinador')
    ]
    rol = models.CharField(max_length=20, choices=ROL, default='-', verbose_name=_("ROL"), validators=[validate_nombre])
    f_sistema = models.DateField()
    h_sistema = models.TimeField()
    pregunta1 = models.CharField(max_length=255, default='Postre favorito', blank=True, null=True)
    pregunta2 = models.CharField(max_length=255, default='Pasatiempo favorito', blank=True, null=True)
    pregunta3 = models.CharField(max_length=255, default='Color favorito', blank=True, null=True)

    def __str__(self):
        return self.nombre_usuario
    
# Modelo para patologías personalizadas
    
class PatologiaPersonalizada(models.Model):
    """Modelo para almacenar patologías agregadas por los usuarios"""
    codigo = models.CharField(max_length=100, unique=True)
    nombre = models.CharField(max_length=500)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    creado_por = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True)
    activo = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = 'Patología Personalizada'
        verbose_name_plural = 'Patologías Personalizadas'
        ordering = ['codigo']
    
    def __str__(self):
        return f"{self.codigo} - {self.nombre}"