from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('contactos', '0003_alter_contacto_apellido_alter_contacto_email_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='ResultadoIA',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('clasificacion', models.CharField(max_length=50)),
                ('resumen', models.TextField()),
                ('recomendacion', models.TextField()),
                ('nivel_prioridad', models.CharField(max_length=20)),
                ('modelo', models.CharField(max_length=100)),
                ('creado_en', models.DateTimeField(auto_now_add=True)),
                ('contacto', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='resultados_ia', to='contactos.contacto')),
                ('creado_por', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='analisis_ia', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-creado_en']},
        ),
    ]
