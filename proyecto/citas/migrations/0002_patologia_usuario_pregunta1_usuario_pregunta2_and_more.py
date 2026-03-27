# Generated manually to restore migration chain
from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):

    dependencies = [
        ('citas', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Patologia',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=255, unique=True)),
                ('descripcion', models.TextField(blank=True, null=True)),
            ],
        ),
        migrations.AddField(
            model_name='usuario',
            name='pregunta1',
            field=models.CharField(default='Postre favorito', max_length=255),
        ),
        migrations.AddField(
            model_name='usuario',
            name='pregunta2',
            field=models.CharField(default='Pasatiempo favorito', max_length=255),
        ),
        migrations.AddField(
            model_name='usuario',
            name='pregunta3',
            field=models.CharField(default='Color favorito', max_length=255),
        ),
        migrations.AddField(
            model_name='usuario',
            name='respuesta1',
            field=models.CharField(blank=True, max_length=255, null=True),
        ),
        migrations.AddField(
            model_name='usuario',
            name='respuesta2',
            field=models.CharField(blank=True, max_length=255, null=True),
        ),
        migrations.AddField(
            model_name='usuario',
            name='respuesta3',
            field=models.CharField(blank=True, max_length=255, null=True),
        ),
    ]
