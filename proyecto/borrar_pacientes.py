from citas.models import Paciente
Paciente.objects.all().delete()
print('Todos los pacientes han sido eliminados.')
