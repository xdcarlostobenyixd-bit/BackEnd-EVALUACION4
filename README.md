# Agenda de Contactos - Evaluacion Sumativa 4

Proyecto Django REST con cliente web. Conserva CRUD, JWT, permisos, CORS,
validaciones y despliegue compatible con PostgreSQL.

## Caracteristicas avanzadas

1. **IA con Google Gemini:** analiza un contacto real seleccionado en el cliente.
   Clasifica el registro, resume la informacion disponible y genera una
   recomendacion de prioridad. El resultado se guarda en `ResultadoIA`,
   asociado al contacto y al usuario.
2. **Grafico dinamico con Chart.js:** consulta datos reales de la API,
   permite cambiar el periodo y muestra contactos creados por mes mediante
   tooltips, ejes interactivos y estados de carga/error.

## Arquitectura

```mermaid
flowchart LR
    U[Usuario] --> C[Cliente web HTML/JS]
    C -->|JWT Bearer| API[Django REST Framework]
    API --> DB[(PostgreSQL o SQLite)]
    C -->|Opcional CDN| CH[Chart.js]
    API -->|API key protegida| G[Google Gemini]
    G -->|JSON validado| API
```

Limites de seguridad: el navegador nunca recibe la clave de Gemini; todas las
acciones de contactos requieren JWT; CORS se restringe por variable de entorno;
la IA aplica timeout, validacion de JSON y limite por usuario.

## Endpoints principales

| Metodo | Endpoint | Descripcion |
|---|---|---|
| POST | `/api/token/` | Iniciar sesion y obtener JWT |
| POST | `/api/token/refresh/` | Renovar access token |
| CRUD | `/api/contactos/` | Gestion de contactos |
| GET | `/api/contactos/estadisticas/?meses=12` | Datos reales para Chart.js |
| POST | `/api/contactos/{id}/analizar-ia/` | Analisis IA asociado al contacto |

## Variables de entorno

Copie `.env.example` como `.env` y complete solo el entorno que corresponda.

- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`
- `CORS_ALLOWED_ORIGINS`
- `DATABASE_URL` (PostgreSQL) o `DB_ENGINE=sqlite`
- Variables PostgreSQL: `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`
- `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS`
- `IA_RATE_LIMIT_PER_MINUTE`

No se deben publicar credenciales reales.

## Ejecucion local reproducible

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Configure DB_ENGINE=sqlite para una ejecucion local sin servidor externo
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Abra `http://127.0.0.1:8000/cliente/` y use las credenciales de prueba creadas
en el paso anterior. No se incluyen usuarios ni claves reales.

Para PostgreSQL configure `DATABASE_URL` o `DB_ENGINE=postgresql` y las variables
de base de datos antes de ejecutar. La estructura SQL se aplica con:

```powershell
python manage.py migrate
```

## Pruebas

```powershell
$env:DB_ENGINE='sqlite'
python manage.py test contactos -v 2
python manage.py check
```

Los casos cubren JWT, CRUD, CORS, estadisticas reales, IA configurada, IA sin
configuracion y persistencia del resultado.

## Separacion backend y frontend

La interfaz independiente esta en [frontend/](/C:/Users/Seek/Downloads/POO/BackEnd EV1/frontend).
No contiene claves ni llama directamente a Gemini: envia las solicitudes al backend
Django mediante JWT.

Para ejecutarla localmente:

```powershell
cd frontend
python -m http.server 5500
```

Luego abre `http://127.0.0.1:5500` e ingresa la URL del backend en el campo
**URL pública del backend**.

### 1. Publicar el backend en Render

El backend necesita PostgreSQL persistente; no uses SQLite en Render porque su
disco gratuito es temporal. Crea una base PostgreSQL gratuita en un proveedor
externo (por ejemplo, Neon) y copia su cadena de conexión `postgresql://...`.
No la publiques en Git ni la pegues en el frontend.

1. Sube los cambios del proyecto a GitHub.
2. En Render, crea un **Blueprint** e importa este repositorio; Render usará
   `render.yaml` para crear el servicio Django.
3. Cuando solicite `DATABASE_URL`, pega la cadena de conexión de PostgreSQL.
   Configura también `GEMINI_API_KEY` como variable secreta en Render.
4. Espera el despliegue. Render ejecuta las migraciones al iniciar el servicio.
   Guarda la URL pública del servicio, por ejemplo `https://agenda-contactos-api.onrender.com`.
5. Crea el usuario administrador desde la Shell del servicio en Render con
   `python manage.py createsuperuser`.

El plan gratuito de Render puede suspender el backend cuando no se usa; la
primera solicitud después de una pausa puede tardar. La base gratuita depende
del proveedor PostgreSQL elegido y sus propias condiciones.

### 2. Publicar el frontend en Vercel

1. En Vercel, importa el mismo repositorio.
2. Configura **Root Directory** como `frontend`.
3. Vercel usará `npm run build` y publicará `dist/`.
4. Abre la URL asignada por Vercel. El frontend ya viene configurado con la URL
   pública del backend en `frontend/config.js`; el campo **URL pública del
   backend** permite cambiarla y guarda el cambio en ese navegador.
5. Copia el dominio de Vercel y agrégalo en la variable `CORS_ALLOWED_ORIGINS`
   del servicio Render, por ejemplo:

```env
CORS_ALLOWED_ORIGINS=https://tu-proyecto.vercel.app
```

Guarda el cambio en Render para que se reinicie el backend. Si el dominio de
Vercel cambia, actualiza esta variable con el nuevo dominio.

## Evidencias y despliegue

Entregue capturas propias del flujo completo: login, CRUD, grafico filtrado,
carga IA, resultado exitoso y respuesta de error 503/429/504. Guarde las
imagenes en `evidencias/` sin datos sensibles.

Las pruebas HTTP estan en `evidencias/postman_collection.json`.
Para publicar: configure variables de entorno en el proveedor, use HTTPS,
agregue la URL publica a `CORS_ALLOWED_ORIGINS` y ejecute migraciones.

## Uso declarado de IA generativa

La IA generativa fue utilizada como apoyo de implementacion y documentacion.
El equipo reviso, adapto y ejecuto las pruebas del codigo. Los resultados
de funcionalidad provienen de Google Gemini y datos reales almacenados en el proyecto.
