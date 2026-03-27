from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('citas', '0017_consulta_diagnostico_consulta_tratamiento_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='paciente',
            name='condicion',
            field=models.TextField(blank=True, null=True, verbose_name='Condición'),
        ),
    ]
