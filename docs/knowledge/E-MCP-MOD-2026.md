# Estándar MCP para Modernización de Productos (E-MCP-MOD-2026)

## 1. Estrategia de Modernización: El Patrón "Strangler Agentic"
*   **Fachada de Adaptación**: El servidor MCP actúa como traductor de peticiones no deterministas (IA) a llamadas deterministas a sistemas legacy.
*   **Migración Incremental**: Lógica de negocio en el backend, orquestación en el agente IA.
*   **Replicación Crítica**: Latencia > 2s exige réplica de lectura optimizada.

## 2. Refactorización para "Code Health" (IA-Ready)
*   **Métrica de Salud**: Prohibido exponer funciones legacy con score < 9.5/10. Descomponer antes de exponer.
*   **Desacoplamiento**: Manejadores `@mcp.tool()` deben ser capas delgadas de validación (input/output). La lógica real vive en el servicio.
*   **Documentación Semántica**: Obligatorio el uso de `llms.txt` como manual de contexto técnico para la IA.

## 3. Diseño de Herramientas: Resultados sobre Operaciones
*   **Herramientas Compuestas (Outcomes)**: Orquestar internamente (ej. `rastrear_ultimo_pedido_por_email` en vez de 3 llamadas atómicas).
*   **Aplanamiento de Argumentos**: Tipos primitivos y enumeraciones estrictas (`Literal`). No objetos anidados complejos.
*   **Manejo de Errores como Observaciones**: Capturar errores y devolver strings útiles para la autocorrección de la IA, no lanzar excepciones genéricas.

## 4. Capa Semántica y Enriquecimiento de Datos
*   **Mapeo de Identificadores**: Traducir UUIDs crípticos a nombres semánticos.
*   **Metadatos de Linaje**: Incluir el origen del dato para trazabilidad.
*   **Paginación Obligatoria**: Límites de 20 a 50 registros por defecto.

## 5. Seguridad en Entornos Híbridos
*   **Identidad Delegada (OBO)**: Ejecución bajo identidad del usuario final (OAuth 2.1). No usar cuentas de servicio globales.
*   **Sanitización Estricta**: Uso de validadores formales (Pydantic/Zod).
*   **Aprobación Humana (HITL)**: Bandera de aprobación obligatoria para operaciones de escritura/borrado.

## Resumen del Flujo de Trabajo
1.  **Identificación**: 5 casos de uso legacy de alto valor.
2.  **Limpieza**: Refactorizar a Code Health 10.0.
3.  **Abstracción**: Herramienta MCP de "alto nivel" (compuesta).
4.  **Enriquecimiento**: Capa semántica (UUID -> Lenguaje Natural).
5.  **Despliegue**: Gateway MCP para monitoreo/auditoría.
