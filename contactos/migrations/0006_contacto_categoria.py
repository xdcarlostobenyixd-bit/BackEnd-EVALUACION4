from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('contactos', '0005_contacto_creado_por'),
    ]

    operations = [
        migrations.AddField(
            model_name='contacto',
            name='categoria',
            field=models.CharField(
                choices=[
                    ('CLIENTE', 'Cliente'),
                    ('PROSPECTO', 'Prospecto'),
                    ('SEGUIMIENTO', 'Seguimiento'),
                    ('SIN_CLASIFICAR', 'Sin clasificar'),
                ],
                default='SIN_CLASIFICAR',
                max_length=20,
            ),
        ),
    ]
