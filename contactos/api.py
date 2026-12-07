import json
import os
from datetime import timedelta
import urllib.error
import urllib.request

from django.core.cache import cache
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework import routers, viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Contacto, ResultadoIA
from .serializers import ContactoSerializer, ResultadoIASerializer


class ResultadoIAViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ResultadoIASerializer

    def get_queryset(self):
        return ResultadoIA.objects.filter(creado_por=self.request.user)

class ContactoViewSet(viewsets.ModelViewSet):
    serializer_class = ContactoSerializer

    def get_queryset(self):
        queryset = Contacto.objects.all()
        if not self.request.user.is_superuser:
            queryset = queryset.filter(creado_por=self.request.user)
        return queryset

    def perform_create(self, serializer):
        serializer.save(creado_por=self.request.user)

    @action(detail=False, methods=['get'], url_path='estadisticas')
    def estadisticas(self, request):
        meses = int(request.query_params.get('meses', 12))
        mesese = max(1, min(meses, 60))
        desde = timezone.now() - timedelta(days=mesese * 31)
        contactos = Contacto.objects.all()
        if not request.user.is_superuser:
            contactos = contactos.filter(creado_por=request.user)

        por_mes = (
            contactos.filter(fecha_creacion__gte=desde)
            .annotate(mes=TruncMonth('fecha_creacion'))
            .values('mes')
            .annotate(total=Count('id'))
            .order_by('mes')
        )
        por_inicial = (
            contactos
            .extra(select={'inicial': 'UPPER(SUBSTR(nombre, 1, 1))'})
            .values('inicial')
            .annotate(total=Count('id'))
            .order_by('inicial')
        )

        return Response({
            'total': contactos.count(),
            'por_mes': [
                {
                    'label': item['mes'].strftime('%Y-%m'),
                    'total': item['total'],
                }
                for item in por_mes
            ],
            'por_inicial': [
                {'label': item['inicial'], 'total': item['total']}
                for item in por_inicial
            ],
        })

    @action(detail=True, methods=['post'], url_path='analizar-ia')
    def analizar_ia(self, request, pk=None):
        contacto = self.get_object()
        env = os.environ
        api_key = env.get('GEMINI_API_KEY', '').strip()
        if not api_key:
            return Response(
                {
                    'detail': 'La integración IA no está configurada.',
                    'code': 'IA_NOT_CONFIGURED',
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        limite = int(env.get('IA_RATE_LIMIT_PER_MINUTE', '5'))
        clave_limite = f'ia-rate:{request.user.pk}'
        usos = cache.get(clave_limite, 0)
        if usos >= limite:
            return Response(
                {
                    'detail': 'Límite de uso alcanzado. Intenta nuevamente en un minuto.',
                    'code': 'IA_RATE_LIMIT',
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        prompt = (
            'Analiza este contacto real y responde únicamente JSON válido con '
            'clasificacion, resumen, recomendacion y nivel_prioridad '
            '(alto, medio o bajo). El campo clasificacion debe ser exactamente '
            'uno de estos valores: Cliente, Prospecto, Seguimiento o Sin clasificar.\n'
            'Clasificación útil para una agenda comercial.\n'
            f'Nombre: {contacto.nombre} {contacto.apellido}\n'
            f'Email: {contacto.email}\n'
            f'Teléfono: {contacto.telefono}\n'
            f'Dirección: {contacto.direccion or "No registrada"}\n'
            f'Categoría manual: {contacto.get_categoria_display()}\n'
        )
        modelo = env.get('GEMINI_MODEL', 'gemini-3.5-flash-lite').strip()
        payload = json.dumps({
            'systemInstruction': {
                'parts': [{
                    'text': (
                        'Eres un asistente de una agenda de contactos. '
                        'No inventes datos ausentes.'
                    ),
                }],
            },
            'contents': [{
                'role': 'user',
                'parts': [{'text': prompt}],
            }],
            'generationConfig': {
                'temperature': 0.2,
                'responseMimeType': 'application/json',
            },
        }).encode('utf-8')

        req = urllib.request.Request(
            (
                'https://generativelanguage.googleapis.com/v1beta/models/'
                f'{modelo}:generateContent?key={api_key}'
            ),
            data=payload,
            headers={
                'Content-Type': 'application/json',
            },
            method='POST',
        )
        try:
            with urllib.request.urlopen(
                req,
                timeout=int(env.get('GEMINI_TIMEOUT_SECONDS', '20')),
            ) as response:
                provider = json.loads(response.read().decode('utf-8'))
        except urllib.error.HTTPError as error:
            try:
                provider_error = json.loads(error.read().decode('utf-8'))
            except (json.JSONDecodeError, UnicodeDecodeError):
                provider_error = {}
            code = 'IA_PROVIDER_ERROR'
            status_code = status.HTTP_502_BAD_GATEWAY
            if error.code == 429:
                code = 'IA_PROVIDER_QUOTA'
                status_code = status.HTTP_429_TOO_MANY_REQUESTS
            return Response(
                {
                    'detail': 'El proveedor IA rechazó o no pudo procesar la solicitud.',
                    'code': code,
                    'provider_model': modelo,
                    'provider': provider_error,
                },
                status=status_code,
            )
        except (urllib.error.URLError, TimeoutError):
            return Response(
                {
                    'detail': 'El proveedor IA no respondió a tiempo.',
                    'code': 'IA_TIMEOUT',
                },
                status=status.HTTP_504_GATEWAY_TIMEOUT,
            )

        try:
            content = provider['candidates'][0]['content']['parts'][0]['text']
            result = json.loads(content.strip().removeprefix('```json').removesuffix('```').strip())
            required = ('clasificacion', 'resumen', 'recomendacion', 'nivel_prioridad')
            if not all(isinstance(result.get(field), str) and result[field].strip() for field in required):
                raise ValueError
            if result['nivel_prioridad'].lower() not in ('alto', 'medio', 'bajo'):
                raise ValueError
            clasificaciones = ('Cliente', 'Prospecto', 'Seguimiento', 'Sin clasificar')
            if result['clasificacion'].strip() not in clasificaciones:
                raise ValueError
        except (KeyError, IndexError, json.JSONDecodeError, ValueError, TypeError):
            return Response(
                {
                    'detail': 'La IA devolvió una respuesta inválida.',
                    'code': 'IA_INVALID_RESPONSE',
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        cache.set(clave_limite, usos + 1, timeout=60)
        resultado = ResultadoIA.objects.create(
            contacto=contacto,
            clasificacion=result['clasificacion'].strip(),
            resumen=result['resumen'].strip(),
            recomendacion=result['recomendacion'].strip(),
            nivel_prioridad=result['nivel_prioridad'].lower(),
            modelo=modelo,
            creado_por=request.user,
        )
        return Response({
            'id': resultado.id,
            'contacto': contacto.id,
            'clasificacion': resultado.clasificacion,
            'resumen': resultado.resumen,
            'recomendacion': resultado.recomendacion,
            'nivel_prioridad': resultado.nivel_prioridad,
            'modelo': resultado.modelo,
        }, status=status.HTTP_201_CREATED)

router = routers.DefaultRouter()
router.register(r'contactos', ContactoViewSet, basename='contacto')
router.register(r'resultados-ia', ResultadoIAViewSet, basename='resultado-ia')