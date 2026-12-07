# Arquitectura ES4

```mermaid
sequenceDiagram
    participant U as Usuario
    participant C as Cliente JS
    participant A as API Django
    participant D as Base de datos
    participant G as Google Gemini

    U->>C: Inicia sesion
    C->>A: POST /api/token/
    A-->>C: access + refresh
    C->>A: GET /api/contactos/ (Bearer)
    A->>D: Lee contactos
    D-->>A: Datos reales
    A-->>C: Lista
    C->>A: GET estadisticas
    A->>D: Agrega por mes
    A-->>C: Series
    C->>C: Actualiza Chart.js
    C->>A: POST analizar-ia/{id}
    A->>D: Obtiene contacto
    A->>G: Prompt sin secretos
    G-->>A: JSON
    A->>A: Valida, limita y controla timeout
    A->>D: Guarda ResultadoIA
    A-->>C: Resultado validado
```

## Responsabilidades

- **Cliente:** autenticacion, formularios, refresco JWT, estados de carga,
  errores, filtro grafico y seleccion del contacto.
- **Django API:** permisos JWT, CRUD, validacion, agregaciones, limites,
  integracion externa y persistencia del resultado.
- **Base de datos:** contactos y resultados IA vinculados.
- **Google Gemini:** clasificacion y recomendacion basadas en datos permitidos.
- **Chart.js:** representacion interactiva de datos agregados.
