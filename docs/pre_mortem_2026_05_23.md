<!-- [skip-adr] análisis de riesgos — no es una decisión arquitectónica -->
# Pre-Mortem Arquitectónico — Stoneworks Ecosystem

**Fecha:** 2026-05-23  
**Alcance:** CornerStone · Lodge · Keystone · deacero-context · cornerstone-agents  
**Método:** Pre-mortem (imaginar que el sistema falló; trabajar hacia atrás para identificar causas)

> Este documento no describe problemas confirmados. Describe los escenarios más probables de falla si el ecosistema continúa en su trayectoria actual sin intervención.

---

## Sección 1 — FMs Obsoletos o con Scope Cambiado

La consolidación Lodge + Keystone dejó obsoletos o parcialmente incorrectos varios failure modes del registro original. Antes de abrir nuevos FMs, estos deben cerrarse o actualizarse.

### FM-01 — Pérdida de telemetría por falla en el servicio de observabilidad

**Estado:** Resuelto parcialmente — requiere cierre formal

Lodge absorbió `cornerstone-observability`. El vector de falla original (dependencia de un servicio externo sin fallback) ahora aplica a Lodge directamente, no a un servicio separado. FM-01 no está resuelto — está *reubicado*. El riesgo real migró a NM-01 (ver Sección 2). Cerrar FM-01 con nota: "vector absorbido por Lodge; ver NM-01."

### FM-02 — Falla en CRISOL Gateway bloqueando todas las tool calls MCP

**Estado:** Obsoleto — CRISOL no existe

`crisol-gateway` fue supersedido por Lodge. El escenario de falla ya no aplica en la forma descrita: no existe un gateway con políticas CEL por tool ni routing path-based. El riesgo de "todas las tool calls bloqueadas" persiste pero bajo una arquitectura diferente (Lodge MCP catalog como punto central). Cerrar FM-02; abrir NM-02 con el modelo actual.

### FM-04 — context-mcp sin resiliencia ante corpus corrupto

**Estado:** Scope cambiado — `context-mcp` no existe

`context-mcp` fue absorbido por Keystone. El escenario sigue siendo válido: si `deacero-context` contiene páginas con WikiLinks rotos, embeddings inválidos, o frontmatter malformado, la búsqueda híbrida puede devolver resultados degradados silenciosamente (sin error explícito). El riesgo cambió de "servicio caído" a "respuestas incorrectas con apariencia de correctas". Actualizar FM-04 para reflejar el nuevo adversario.

---

## Sección 2 — Nuevos Failure Modes de la Consolidación

La consolidación de 6 servicios en 3 (y el crecimiento de responsabilidades de Lodge) creó riesgos sistémicos no presentes en el diseño original.

---

### NM-01 — Lodge como SPOF de alta superficie

**¿Qué falla?**  
Lodge es ahora el único punto de falla para: registro de proyectos, RBAC, catálogo MCP, observabilidad, webhooks inbound (GitHub, SonarQube, CI) y webhooks outbound, y el frontend de gobernanza. Un fallo de Lodge no solo cae el gateway — cae la gobernanza, la telemetría, y la auditoría simultáneamente.

**¿Por qué es probable?**  
La consolidación fue explícitamente pragmática (ADR-0089). El scope de Lodge creció sin que se revisaran los SLOs. Actualmente no hay evidencia de replica set para PostgreSQL, ni rate-limiting documentado en el endpoint `/api/v1/events` (que recibe toda la telemetría de todos los proyectos activos).

**Consecuencia:**  
Un fallo de Lodge durante una sesión de agentes activa (por ejemplo, are-modernization con 3 agentes paralelos) produce: pérdida de telemetría, impossibilidad de registrar nuevos proyectos, degradación del catálogo MCP, y ausencia de alertas de presupuesto. El equipo no sabe que el ecosistema está en estado parcial.

**Recomendaciones:**
- Definir SLO explícito para Lodge (uptime, latencia P99 en `/api/v1/events`)
- Implementar circuit breaker en el cliente `cornerstone` antes de emitir eventos: si Lodge no responde en N ms, continuar la sesión y bufferear localmente
- Auditar `/api/v1/events`: ¿tiene rate limiting? ¿puede ser floodeado por un agente en bucle?
- Documentar qué funcionalidad continúa operando si Lodge cae (respuesta: ninguna — eso es el riesgo)

---

### NM-02 — Degradación silenciosa del catálogo MCP

**¿Qué falla?**  
Lodge mantiene el catálogo MCP en base de datos. Un servidor MCP registrado que cambia de URL, o que cae, no es detectado automáticamente. Los agentes continúan invocando tools contra un endpoint fantasma — sin error observable si Lodge no valida liveness.

**¿Por qué es probable?**  
El diseño del catálogo (ADR-0089) no especifica health checks activos sobre los servidores registrados. `lodge_list_mcp_catalog` devuelve entradas de BD — no valida que los endpoints respondan.

**Consecuencia:**  
Un proyecto hereda del catálogo un servidor MCP que lleva semanas caído. Los agentes fallan con errores de timeout, el error no se correlaciona con el catálogo, y el tiempo de diagnóstico es alto.

**Recomendaciones:**
- Agregar campo `last_health_check` al modelo MCP en BD y un job periódico de liveness
- `lodge_list_mcp_catalog` debería retornar `status: degraded` para servidores sin health check reciente
- Abrir issue para definir TTL de entradas en el catálogo

---

### NM-03 — Keystone + deacero-context como SPOF de conocimiento

**¿Qué falla?**  
Si Keystone cae, ningún agente en ningún proyecto puede acceder al corpus. Si `deacero-context` recibe un commit con un archivo de gran tamaño o con embeddings inválidos, la re-indexación puede degradar todo el corpus (no solo el archivo nuevo).

**¿Por qué es probable?**  
Keystone es thread-safe y tiene 100% de cobertura de tests, pero no hay evidencia de:
- Rollback de indexación en caso de ingestión parcialmente fallida
- Límite de tamaño en `kdb_ingest`
- Estrategia de DR para el índice BM25 + vectorstore
- Separación entre índice de staging y producción

**Consecuencia:**  
Un agente que invoca `kdb_ingest` con un documento malformado (frontmatter inválido, WikiLinks en bucle, embedding que supera límites de la API de Gemini) puede dejar el índice en estado parcialmente corrupto. Los demás agentes reciben resultados degradados silenciosamente — el grafo de WikiLinks puede entrar en bucle BFS si hay un ciclo no detectado.

**Recomendaciones:**
- Implementar validación de frontmatter y tamaño antes de indexar en `kdb_ingest`
- Detectar ciclos en el grafo de WikiLinks durante la ingestión (no solo en tiempo de consulta)
- Definir límite explícito en la profundidad BFS de `kdb_get_related`
- Documentar procedimiento de restauración del índice desde `deacero-context` como fuente de verdad

---

### NM-04 — Downgrade del modelo de seguridad sin compensating controls

**¿Qué falla?**  
La arquitectura propuesta (`proposed_architecture/crisol_gateway.mermaid`) definía un modelo de seguridad en capas: Pomerium como auth proxy, AgentGateway con políticas CEL por tool, y routing path-based por servicio. Lodge implementó GitHub OAuth Device Flow con RBAC de dos roles (admin/user).

Esto es una degradación de tres capas a una — y el ADR-0089 lo documenta pero no especifica qué compensating controls reemplazan las capas eliminadas.

**¿Por qué es probable?**  
La arquitectura propuesta existía por razones concretas: granularidad de permisos por tool, separación de tráfico por tipo de servicio, y un modelo de autorización evaluable (CEL). Con Lodge, un token válido de GitHub da acceso a todas las herramientas del catálogo MCP que el rol permite — sin restricción por tool ni por contexto de proyecto.

**Consecuencia potencial:**  
Un agente con credenciales válidas puede invocar cualquier tool del catálogo, incluyendo `kdb_ingest` (que modifica el corpus), `lodge_register_project` (que crea entradas en BD), o tools de otros proyectos si el catálogo no tiene aislamiento por proyecto. En entornos con datos ICS/OT expuestos vía MCP, esto es relevante desde una perspectiva IEC 62443 (zone and conduit model).

**Recomendaciones:**
- Documentar explícitamente los compensating controls del modelo Lodge vs el modelo propuesto
- Definir si el catálogo MCP tiene aislamiento por proyecto o es global — si es global, ¿quién puede invocar `kdb_ingest`?
- Evaluar si el RBAC de dos roles es suficiente o si se necesita un tercer rol (agent-readonly) para proyectos que solo consumen conocimiento
- Antes de conectar tools de sistemas OT/ICS al catálogo Lodge, revisar con el equipo de ciberseguridad

---

### NM-05 — Estado de transición sin política de deprecación

**¿Qué falla?**  
Los repos legacy (`cornerstone-observability`, `crisol-gateway`, `context-mcp`, `knowledge-base`, `Skills`) aún existen en GitHub. No están archivados. No hay fecha de deprecación documentada. Un nuevo proyecto que descubre estos repos por búsqueda orgánica en la org puede instalarlos creyendo que están activos.

**¿Por qué es probable?**  
La consolidación ocurrió sin cleanup formal. Los issues abiertos en repos legacy pueden recibir tráfico de búsqueda. Las dependencias en proyectos `are-modernization` u `order-entry` hacia versiones antiguas de estos repos no están inventariadas.

**Consecuencia:**  
Un agente nuevo (o un desarrollador nuevo) sigue instrucciones de un repo obsoleto, configura `cornerstone-observability` en lugar de Lodge, y emite telemetría a un servicio que nadie monitorea. El equipo asume que Lodge está recibiendo eventos; en realidad está recibiendo nada.

**Recomendaciones:**
- Archivar los repos legacy en GitHub (acción inmediata, sin riesgo)
- Agregar a cada repo archivado un `README.md` de 3 líneas: "Este repo está archivado. Su funcionalidad fue absorbida por [X]. Ver [link]."
- Auditar `are-modernization` y `order-entry` para detectar dependencias vivas hacia repos legacy

---

### NM-06 — Lodge threat model no mergeado

**¿Qué falla?**  
El threat model de Lodge existe en la rama `docs/import-threat-model` — no está en `main`. Esto significa que el análisis de seguridad formal del componente más crítico del ecosistema no forma parte del baseline de documentación.

**¿Por qué es problema ahora?**  
El threat model no mergeado no es visible en el ADR index, no aparece en MkDocs, y no puede ser referenciado por otros ADRs. Si un ADR futuro necesita citar el threat model, lo encontrará en una rama que puede divergir de main.

**Recomendaciones:**
- Mergear `docs/import-threat-model` a main antes de cualquier despliegue de Lodge en producción
- Agregar un check en CI que falle si existe un archivo `threat_model*.md` en cualquier rama que no sea main por más de 30 días

---

## Sección 3 — Riesgo de Drift entre Documentación y Estado Real

Este es el riesgo más inmediato: la documentación que estamos publicando hoy describe un ecosistema que el código aún no refleja completamente.

### Contradicción viva #1 — Referencias a `crisol-context-mcp`

Los siguientes archivos en `cornerstone` main aún referencian repos obsoletos:

| Archivo | Línea aprox. | Referencia obsoleta |
|---|---|---|
| `AGENTS.md` | 104 | `deagentic/crisol-context-mcp` |
| `README.md` | 86 | `deagentic/crisol-context-mcp` |

Un agente que lea `AGENTS.md` (que es el primer bootstrap de toda sesión) recibirá instrucciones de conectarse a un repo que no existe o está archivado. Esto no es una inconsistencia menor — `AGENTS.md` es el documento de mayor prioridad del ecosistema.

**Acción requerida antes de publicar READMEs:** Corregir estas referencias a `deagentic/keystone`.

### Contradicción viva #2 — `AGENTIC_TELEMETRY_URL` en tests y ARCHITECTURE.md

Los tests y la documentación de arquitectura aún asumen que existe un servicio de observabilidad independiente al que apunta `AGENTIC_TELEMETRY_URL`. Lodge absorbió ese servicio — pero si los tests mockan un endpoint de observabilidad separado, están probando una integración que ya no existe.

**Riesgo:** Los tests pasan en CI pero no prueban la integración real con Lodge. Un cambio en el endpoint de Lodge puede romper la telemetría en producción sin que CI lo detecte.

**Acción requerida:** Auditar los tests que usan `AGENTIC_TELEMETRY_URL` y actualizar para apuntar al endpoint de Lodge.

### Contradicción viva #3 — ADR-0063 referencia `context-mcp.yaml` en crisol-gateway

ADR-0063 cita un archivo de configuración que pertenece a la arquitectura CRISOL — una arquitectura que no existe. Cualquier agente que use `kdb_get_org_adr` y reciba ADR-0063 como contexto estará trabajando con un mapa incorrecto del ecosistema.

**Acción requerida:** Agregar una nota de supersesión al encabezado de ADR-0063 citando ADR-0089.

---

## Resumen de Prioridades

| Prioridad | Acción | Riesgo si se omite |
|---|---|---|
| **Inmediata** | Corregir `AGENTS.md` y `README.md` — eliminar refs a `crisol-context-mcp` | Agentes siguen instrucciones rotas desde el primer bootstrap |
| **Inmediata** | Mergear `docs/import-threat-model` a main | Lodge sin threat model formal en despliegue de producción |
| **Alta** | Archivar repos legacy en GitHub | Proyectos nuevos instalan servicios obsoletos |
| **Alta** | Auditar tests con `AGENTIC_TELEMETRY_URL` | CI no detecta regresiones en integración Lodge |
| **Alta** | Circuit breaker en cliente cornerstone → Lodge | Caída de Lodge interrumpe todas las sesiones activas sin fallback |
| **Media** | Health checks activos en catálogo MCP Lodge | Agentes invocan tools contra endpoints fantasma |
| **Media** | Validación de ingestión en `kdb_ingest` | Un documento malformado puede corromper el índice Keystone |
| **Media** | Nota de supersesión en ADR-0063 | Contexto histórico incorrecto servido a agentes |
| **Baja** | Documentar compensating controls del modelo de seguridad Lodge | Gap de auditoría si se conectan sistemas OT/ICS |
| **Baja** | Definir TTL para entradas en catálogo MCP | Catálogo crece sin limpieza indefinidamente |

---

## Qué NO está en riesgo

Para calibrar: estas son las áreas donde el ecosistema tiene cobertura sólida y no generan FMs nuevos:

- **Keystone internals**: hexagonal, thread-safe, 100% coverage, RRF implementado — el riesgo es de ingestión (input), no de búsqueda (core)
- **ADR-gate CI**: funciona y es enforced — el riesgo de "decisiones sin documentar" está mitigado
- **Learning Protocol**: bien definido y operando — el riesgo es de adopción inconsistente, no de diseño
- **Multi-agent coordination**: SYNC.md + swarm-anti-drift resuelve el problema de desincronización
- **Skills taxonomy**: 3 capas con evals — el riesgo de regresión está cubierto por el eval gate

---

*Generado como análisis prospectivo. Para convertir NMs en issues de GitHub con label `pre-mortem`, ejecutar `gh issue create` con los campos correspondientes tras revisión del equipo.*  
*Relacionado: [ADR-0089](adr/ADR-0089-lodge-platform-server.md) · [priorities.md](priorities.md) · [general_architecture.md](general_architecture.md)*
