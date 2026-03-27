from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('citas', '0018_add_paciente_condicion'),
    ]

    operations = [
        migrations.AddField(
            model_name='paciente',
            name='cod_telef_casa',
            field=models.CharField(blank=True, choices=[('0212', '0212'), ('0243', '0243'), ('0241', '0241'), ('0251', '0251'), ('0255', '0255'), ('0276', '0276')], max_length=4, null=True, default='0212', verbose_name='Código Telefónico Casa'),
        ),
        migrations.AddField(
            model_name='paciente',
            name='telefono_casa',
            field=models.CharField(blank=True, max_length=7, null=True, verbose_name='Teléfono casa'),
        ),
    ]
