import os
import sys
import django
from datetime import date

# Ensure project root is on sys.path (helps when running the script directly)
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ctp.settings')
django.setup()

from citas.models import Paciente

# Attempt to create two patients with same edad to verify unique constraint removed

cedulas = ['90000001', '90000002']
try:
    for i, ced in enumerate(cedulas, start=1):
        p = Paciente(
            cedula=ced,
            nombre_p=f'Test{i}',
            apellido_p='User',
            edad='30',
            f_nac=date(1995,1,1),
            sexo='Masculino',
            direccion='Calle Test',
            cod_telef='0412',
            telefono_movil=None,
            f_sistema=date.today()
        )
        p.save()
        print(f'Created paciente id_paciente={p.id_paciente} cedula={p.cedula} edad={p.edad}')
    print('Both patients created successfully — UNIQUE constraint on edad is not present.')
except Exception as e:
    print('Error while creating patients:', e)
    raise
