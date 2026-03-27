import os
import sys
import django

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ctp.settings')
django.setup()

from citas.models import Paciente

cedulas = ['90000001','90000002','90000003','90000004','90000005','90000006','90000007','90000008']
qs = Paciente.objects.filter(cedula__in=cedulas)
print('Found', qs.count(), 'test patients to delete')
qs.delete()
print('Deleted test patients')
