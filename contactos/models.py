from django.db import models

class Contacto(models.Model):
    CATEGORIA_CLIENTE = 'CLIENTE'
    CATEGORIA_PROSPECTO = 'PROSPECTO'
    CATEGORIA_SEGUIMIENTO = 'SEGUIMIENTO'
    CATEGORIA_SIN_CLASIFICAR = 'SIN_CLASIFICAR'
    CATEGORIAS = [
        (CATEGORIA_CLIENTE, 'Cliente'),
        (CATEGORIA_PROSPECTO, 'Prospecto'),
        (CATEGORIA_SEGUIMIENTO, 'Seguimiento'),
        (CATEGORIA_SIN_CLASIFICAR, 'Sin clasificar'),
    ]

    nombre = models.CharField(max_length=100)
    apellido = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    telefono = models.CharField(max_length=20)
    direccion = models.CharField(max_length=200, blank=True, null=True)
    categoria = models.CharField(
        max_length=20,
        choices=CATEGORIAS,
        default=CATEGORIA_SIN_CLASIFICAR,
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    creado_por = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        related_name='contactos',
        null=True,
        blank=True,
    )

    def __str__(self):
        return f"{self.nombre} {self.apellido}"


class ResultadoIA(models.Model):
    contacto = models.ForeignKey(
        Contacto,
        on_delete=models.CASCADE,
        related_name='resultados_ia',
    )
    clasificacion = models.CharField(max_length=50)
    resumen = models.TextField()
    recomendacion = models.TextField()
    nivel_prioridad = models.CharField(max_length=20)
    modelo = models.CharField(max_length=100)
    creado_por = models.ForeignKey(
        'auth.User',
        on_delete=models.CASCADE,
        related_name='analisis_ia',
    )
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado_en']