from django.test import TestCase
from django.urls import reverse
from .models import Paciente, Cita, Medico


class CitaPacienteAPITest(TestCase):
    def setUp(self):
        # Required date fields and email/phone defaults must be provided to satisfy model constraints
        self.paciente = Paciente.objects.create(
            cedula='00000001',
            nombre_p='Juan',
            apellido_p='Perez',
            edad='30',
            f_nac='1995-01-01',
            sexo='Masculino',
            direccion='Calle 1',
            telefono_movil='1234567',
            f_sistema='2025-10-01'
        )
        self.medico = Medico.objects.create(
            nombre_med='Ana',
            apellido_med='Lopez',
            telefono_movil='7654321',
            direcc_med='Clinica Central'
        )
        # h_cita was removed from the model; create Cita without it
        self.cita = Cita.objects.create(paciente=self.paciente, medico=self.medico, f_cita='2025-10-01', tension_arterial='Regular', motiv_c='Consulta')

    def test_get_paciente_for_cita(self):
        url = reverse('api_cita_paciente', args=[self.cita.id_cita])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['nombre'], 'Juan')
        self.assertEqual(data['apellido'], 'Perez')

    def test_cita_not_found(self):
        url = reverse('api_cita_paciente', args=[999999])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 404)

    def test_paciente_por_cedula_found(self):
        url = reverse('paciente_por_cedula') + f'?cedula={self.paciente.cedula}'
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data.get('found'))
        self.assertEqual(data.get('nombre'), 'Juan')
        self.assertEqual(data.get('apellido'), 'Perez')

    def test_paciente_por_cedula_not_found(self):
        url = reverse('paciente_por_cedula') + '?cedula=99999999'
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertFalse(data.get('found'))
