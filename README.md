# Agenda de Contactos — Evaluacion Sumativa 4

Agenda web para administrar contactos y apoyar su seguimiento. El proyecto conserva
una API REST en Django y un cliente web independiente; integra Google Gemini para
analizar un contacto seleccionado y Chart.js para visualizar estadisticas de la API.

## Problema, usuarios y valor

La gestion de contactos requiere buscar registros y decidir a cuales dar seguimiento.
La aplicacion permite a usuarios autenticados administrar sus contactos, consultar
indicadores agregados y solicitar un resumen y recomendacion asistidos por IA.

La IA entrega una sugerencia, no toma decisiones ni modifica contactos por si sola.
El grafico muestra cantidades reales agrupadas por mes. No se ha medido una reduccion
de tiempo de gestion; ese valor debe validarse con usuarios.

## Funcionalidades

- CRUD de contactos con categoria, validacion de correo y telefono.
- Autenticacion JWT y aislamiento de contactos por usuario en la API.
- Analisis contextual con Google Gemini: clasificacion, resumen, recomendacion y
  prioridad; el resultado queda asociado al contacto y al usuario.
- Historial de resultados de IA.
- Grafico de contactos creados por mes, selector de periodo y tooltip con valores.
- Interfaz web independiente, estados de carga/error y estilos responsive.


## Despliegue actual

- **Cliente Vercel:** <https://agenda-contactos-frontend.vercel.app/>
- **Backend Render:** <https://agenda-contactos-api-cuyv.onrender.com/>
- **API protegida de contactos:** <https://agenda-contactos-api-cuyv.onrender.com/api/contactos/>

El `401` al abrir la API protegida sin iniciar sesion es esperado. El cliente usa
por defecto la URL del backend indicada en `frontend/config.js`.

### Backend en Render

`render.yaml` instala dependencias, ejecuta `collectstatic` y aplica migraciones
antes de iniciar Gunicorn. Configura en Render `DATABASE_URL` (PostgreSQL),
`GEMINI_API_KEY` y `CORS_ALLOWED_ORIGINS` con el dominio exacto de Vercel.
Render genera `SECRET_KEY`; mantén `DEBUG=False`. PostgreSQL debe ser persistente:
no uses SQLite para el despliegue.


### Cliente en Vercel

Importa el repositorio y configura **Root Directory** como `frontend`. El comando
`npm run build` genera `frontend/dist/`, que es el directorio de salida publicado.
Tras cambiar el dominio de Vercel, actualiza `CORS_ALLOWED_ORIGINS` en Render.

## IA Generativa

Se uso la ayuda de la IA generativa en lo casos de separar el frontend del backend y poder hacer funcionar bien la incluión de la Ia al API, aparte de explicar de manera clara y más simple el funcionamiento y el paso a paso de como se hace cada coas