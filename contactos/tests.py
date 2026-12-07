from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from django.core.cache import cache
from unittest.mock import MagicMock, patch
import json
import os

from .models import Contacto, ResultadoIA


class ContactosApiTests(TestCase):
    def setUp(self):
        User.objects.create_user(
            username='api-user',
            password='test-password-123',
        )
        self.client = APIClient()

    def authenticate(self):
        response = self.client.post(
            '/api/token/',
            {'username': 'api-user', 'password': 'test-password-123'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {response.data['access']}"
        )

    def contact_data(self, **overrides):
        return {
            'nombre': 'Ana',
            'apellido': 'Pérez',
            'email': 'ANA@example.com',
            'telefono': '912345678',
            'direccion': 'Santiago',
            'categoria': 'CLIENTE',
            **overrides,
        }

    def test_contacts_api_requires_jwt(self):
        response = self.client.get('/api/contactos/')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_issue_and_refresh(self):
        response = self.client.post(
            '/api/token/',
            {'username': 'api-user', 'password': 'test-password-123'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        refresh_response = self.client.post(
            '/api/token/refresh/',
            {'refresh': response.data['refresh']},
            format='json',
        )
        self.assertEqual(refresh_response.status_code, status.HTTP_200_OK)
        self.assertIn('access', refresh_response.data)

    def test_authenticated_contact_crud_and_domain_validation(self):
        self.authenticate()

        create_response = self.client.post(
            '/api/contactos/',
            self.contact_data(),
            format='json',
        )
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_response.data['email'], 'ana@example.com')
        self.assertEqual(create_response.data['telefono'], '912345678')
        self.assertEqual(create_response.data['categoria'], 'CLIENTE')
        contact_id = create_response.data['id']

        list_response = self.client.get('/api/contactos/')
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)

        duplicate_response = self.client.post(
            '/api/contactos/',
            self.contact_data(email='ana@example.com'),
            format='json',
        )
        self.assertEqual(
            duplicate_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        invalid_response = self.client.post(
            '/api/contactos/',
            self.contact_data(email='correo-invalido', telefono='123'),
            format='json',
        )
        self.assertEqual(invalid_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', invalid_response.data)
        self.assertIn('telefono', invalid_response.data)

        update_response = self.client.patch(
            f'/api/contactos/{contact_id}/',
            {'direccion': 'Valparaíso'},
            format='json',
        )
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertEqual(update_response.data['direccion'], 'Valparaíso')

        delete_response = self.client.delete(f'/api/contactos/{contact_id}/')
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Contacto.objects.filter(pk=contact_id).exists())

    def test_web_client_is_available_without_api_authentication(self):
        response = self.client.get('/cliente/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, 'Centro de contactos inteligente')

    def test_cors_allows_configured_local_client_origin(self):
        response = self.client.options(
            '/api/contactos/',
            HTTP_ORIGIN='http://localhost:5173',
            HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET',
        )

        self.assertEqual(
            response['Access-Control-Allow-Origin'],
            'http://localhost:5173',
        )

    def test_cors_rejects_unconfigured_origin(self):
        response = self.client.options(
            '/api/contactos/',
            HTTP_ORIGIN='https://untrusted.example',
            HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET',
        )

        self.assertNotIn('Access-Control-Allow-Origin', response)

    def test_statistics_endpoint_returns_real_project_data(self):
        self.authenticate()
        user = User.objects.get(username='api-user')
        Contacto.objects.create(**self.contact_data(), creado_por=user)

        response = self.client.get('/api/contactos/estadisticas/?meses=12')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total'], 1)
        self.assertIsInstance(response.data['por_mes'], list)
        self.assertIsInstance(response.data['por_inicial'], list)

    def test_ai_endpoint_reports_missing_configuration_as_error(self):
        self.authenticate()
        user = User.objects.get(username='api-user')
        contact = Contacto.objects.create(**self.contact_data(), creado_por=user)
        cache.clear()

        with patch.dict(os.environ, {'GEMINI_API_KEY': ''}):
            response = self.client.post(
                f'/api/contactos/{contact.id}/analizar-ia/',
                {},
                format='json',
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
        self.assertEqual(response.data['code'], 'IA_NOT_CONFIGURED')

    def test_ai_endpoint_success_stores_linked_result(self):
        self.authenticate()
        user = User.objects.get(username='api-user')
        contact = Contacto.objects.create(**self.contact_data(), creado_por=user)
        cache.clear()
        provider_payload = {
            'candidates': [{
                'content': {
                    'parts': [{
                        'text': json.dumps({
                        'clasificacion': 'Cliente',
                        'resumen': 'Contacto completo y ubicado en Santiago.',
                        'recomendacion': 'Realizar seguimiento comercial.',
                        'nivel_prioridad': 'alto',
                        }),
                    }],
                },
            }],
        }
        provider_response = MagicMock()
        provider_response.read.return_value = json.dumps(provider_payload).encode()
        provider_response.__enter__.return_value = provider_response

        with patch.dict(
            os.environ,
            {
                'GEMINI_API_KEY': 'test-key',
                'GEMINI_MODEL': 'gemini-3.5-flash-lite',
                'GEMINI_TIMEOUT_SECONDS': '20',
            },
        ):
            with patch('contactos.api.urllib.request.urlopen', return_value=provider_response):
                response = self.client.post(
                    f'/api/contactos/{contact.id}/analizar-ia/',
                    {},
                    format='json',
                )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['contacto'], contact.id)
        self.assertEqual(response.data['nivel_prioridad'], 'alto')
        self.assertTrue(contact.resultados_ia.filter(pk=response.data['id']).exists())

    def test_ai_endpoint_rejects_invalid_provider_json(self):
        self.authenticate()
        user = User.objects.get(username='api-user')
        contact = Contacto.objects.create(**self.contact_data(), creado_por=user)
        cache.clear()
        provider_payload = {
            'candidates': [{
                'content': {
                    'parts': [{'text': '{"clasificacion":"incompleto"}'}],
                },
            }],
        }
        provider_response = MagicMock()
        provider_response.read.return_value = json.dumps(provider_payload).encode()
        provider_response.__enter__.return_value = provider_response

        with patch.dict(
            os.environ,
            {
                'GEMINI_API_KEY': 'test-key',
                'GEMINI_MODEL': 'gemini-3.5-flash-lite',
                'GEMINI_TIMEOUT_SECONDS': '20',
            },
        ):
            with patch('contactos.api.urllib.request.urlopen', return_value=provider_response):
                response = self.client.post(
                    f'/api/contactos/{contact.id}/analizar-ia/',
                    {},
                    format='json',
                )

        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertEqual(response.data['code'], 'IA_INVALID_RESPONSE')

    def test_ai_endpoint_applies_user_rate_limit(self):
        self.authenticate()
        user = User.objects.get(username='api-user')
        contact = Contacto.objects.create(**self.contact_data(), creado_por=user)
        cache.set('ia-rate:1', 5, timeout=60)

        with patch.dict(
            os.environ,
            {
                'GEMINI_API_KEY': 'test-key',
                'IA_RATE_LIMIT_PER_MINUTE': '5',
            },
        ):
            response = self.client.post(
                f'/api/contactos/{contact.id}/analizar-ia/',
                {},
                format='json',
            )

        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(response.data['code'], 'IA_RATE_LIMIT')

    def test_contacts_and_ai_history_are_private_to_normal_users(self):
        other_user = User.objects.create_user(
            username='other-user',
            password='test-password-123',
        )
        contact = Contacto.objects.create(
            **self.contact_data(),
            creado_por=other_user,
        )
        user = User.objects.get(username='api-user')
        ResultadoIA.objects.create(
            contacto=contact,
            clasificacion='Prueba',
            resumen='Resumen privado',
            recomendacion='No compartir',
            nivel_prioridad='bajo',
            modelo='test',
            creado_por=other_user,
        )
        contact.creado_por = user
        contact.save()

        self.authenticate()
        list_response = self.client.get('/api/contactos/')
        history_response = self.client.get('/api/resultados-ia/')

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)
        self.assertEqual(list_response.data[0]['id'], contact.id)
        self.assertEqual(history_response.status_code, status.HTTP_200_OK)
        self.assertEqual(history_response.data, [])
