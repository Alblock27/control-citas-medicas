import os
import sys

proj_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ctp.settings')
import django
django.setup()

from citas.models import Paciente

pacs = Paciente.objects.all()
print('Found', pacs.count(), 'pacientes')
for p in pacs:
    print(p.id_paciente, p.cedula, p.nombre_p, p.apellido_p)
