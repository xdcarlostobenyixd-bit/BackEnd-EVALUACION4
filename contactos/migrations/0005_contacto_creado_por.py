from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def asignar_propietario_existente(apps, schema_editor):
    Contacto = apps.get_model('contactos', 'Contacto')
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))
    propietario = User.objects.filter(is_superuser=True).order_by('id').first()
    if propietario:
        Contacto.objects.filter(creado_por__isnull=True).update(creado_por=propietario)


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('contactos', '0004_resultadoia'),
    ]

    operations = [
        migrations.AddField(
            model_name='contacto',
            name='creado_por',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='contactos',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(asignar_propietario_existente, migrations.RunPython.noop),
    ]
