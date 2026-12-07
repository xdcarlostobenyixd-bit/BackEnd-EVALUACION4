# Informe breve de valor

## Problema y usuario

La agenda ya permite administrar contactos, pero no ayuda a priorizar seguimientos
ni a interpretar rapidamente el volumen registrado. El usuario principal es el
personal administrativo/comercial que necesita decidir a quien contactar primero
y observar tendencias de crecimiento.

## Decisiones tecnicas

**IA de Google Gemini.** Convierte datos reales de un contacto en una clasificacion,
resumen y recomendacion accionable. Se eligio por su API compatible, cuota
gratuita disponible segun el plan y posibilidad de mantener la clave fuera del
navegador. El resultado se persiste y se vincula al contacto y usuario.

**Chart.js.** Permite explorar el volumen mensual con filtros, tooltips y
diseno responsive sin incorporar un servidor especializado adicional. Los datos
se generan desde el CRUD de Django y no son datos simulados.

## Seguridad y calidad

JWT protege ambos endpoints. Gemini recibe solo datos del contacto seleccionado,
desde el backend, y usa clave por entorno. Se aplican timeout, manejo de cuotas,
validacion de JSON, limite por usuario y mensajes comprensibles. CORS y secretos
se configuran mediante variables.

## Limitaciones y costos

Gemini depende de conexion y cuota externa; su indisponibilidad genera 502/504,
cuota 429 y configuracion ausente 503. Chart.js requiere acceso al CDN o una
bundled alternativa offline. PostgreSQL es preferido en produccion; SQLite ofrece
una ejecucion local reproducible.

## Mejora futura

Agregar historial visible de analisis, propiedad por usuario, cache de resultados,
metricas por direccion o tipo de contacto y alertas de seguimiento. Con datos
suficientes, el sistema podria comparar prioridades historicas y medir conversion.
