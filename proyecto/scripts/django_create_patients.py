from datetime import date
from citas.models import Paciente

cedulas = ['90000007','90000008']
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
print('Done')
