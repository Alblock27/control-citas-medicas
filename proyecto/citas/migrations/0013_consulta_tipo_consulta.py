from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('citas', '0012_alter_medico_telefono_movil_alter_paciente_tip_doc'),
    ]

    operations = [
        migrations.AddField(
            model_name='consulta',
            name='tipo_consulta',
            field=models.CharField(
                choices=[('NC', 'Nueva Consulta'), ('REC', 'Reconsulta')],
                default='NC',
                max_length=3,
                verbose_name='Tipo de Consulta'
            ),
        ),
    ]