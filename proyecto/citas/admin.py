from django.contrib import admin
from .models import (
	Paciente,
	Medico,
	Consulta,
	Cita,
	Historial,
	Usuario,
)


admin.site.register(Paciente)
admin.site.register(Medico)
admin.site.register(Consulta)
admin.site.register(Cita)
admin.site.register(Historial)
admin.site.register(Usuario)
