# Pre-Mortem — Cornerstone v1.x Community Edition

> **Fecha del ejercicio:** 2026-05-14
> **Método:** Imaginamos que Cornerstone v1.x fue declarado fallido en Q1 2027.
> Trabajamos hacia atrás para identificar las causas. El objetivo no es criticar
> el diseño — es protegerlo.

---

## Escenario A — "El framework que nadie pudo instalar"

Es diciembre de 2026. Tres equipos piloto adoptaron Cornerstone. El equipo de
plataforma lleva seis semanas sin poder onboardear al cuarto equipo. El problema:
la instancia de **CornerStone Server** (`cs.empresa.com`) que describe
`bootstrap.mermaid` requiere 14 pasos manuales de configuración que no están
documentados en ninguno de los 14 diagramas de esta carpeta. El servidor existe en
la mente del equipo fundador, pero no hay un diagram de despliegue que lo materialice.
`cornerstone new` devuelve `Connection refused` para cualquier organización que no
haya recibido asistencia directa del equipo core.

## Escenario B — "El gateway sin RBAC real"

Es febrero de 2027. Crisol Gateway está en producción. Un auditor de seguridad
descubre que el CEL fino por tool (`workspace_groups.rs`) nunca se implementó —
el módulo fue marcado como "futuro" en `crisol_gateway.mermaid` y nunca se asignó
a ningún sprint. El gateway valida el JWT pero evalúa `workspace.groups` contra un
mapa vacío. Todos los usuarios autenticados tienen acceso a todas las tools.
La promesa de RBAC granular nunca fue real.

## Escenario C — "El knowledge bridge se convirtió en un cementerio"

Es marzo de 2027. El equipo de arqueología ha corrido 200 sesiones. `FINDINGS.md`
tiene 4,200 entradas. Los agentes siguen escribiendo en él de forma concurrente
(dos sesiones paralelas de `software-archeologist` abren el mismo archivo y hacen
append simultáneo). La búsqueda híbrida BM25+semántica de Keystone devuelve
resultados de hace ocho meses como "top-1". Nadie confía en la KDB. El
`learning-protocol` sigue registrando, nadie consume.

---

## Catálogo de Modos de Fallo

### P0 — Críticos (bloquean adopción o seguridad)

#### FM-01 · CornerStone Server no está especificado como deployable

**Fuente:** `bootstrap.mermaid` pasos 2–10, `device_enrolement.mermaid`.

`cornerstone new` hace `POST /api/v1/projects/init` a un servidor central. El flujo
de Device Flow también lo requiere. **Este servidor no tiene diagrama propio, no tiene
starter, no tiene Dockerfile en el repo.** Es la pieza más crítica del flujo de
onboarding L0 y es la más opaca del set.

**Modo de fallo:** Cualquier organización que quiera auto-desplegar Cornerstone
choca con este vacío en el primer día. Los equipos que lo consiguen son los que
reciben asistencia directa del equipo core.

**Mitigación:** Crear `cornerstone_server.mermaid` con su arquitectura. Añadir un
starter `server` o un `docker-compose.yml` de referencia. Hasta entonces, el flujo
de onboarding descrito en L0 es **aspiracional, no ejecutable**.

---

#### FM-02 · `workspace_groups.rs` es vaporware del que depende el RBAC fino

**Fuente:** `crisol_gateway.mermaid` subgraph `WS_FUTURE`, clase `future`.

El RBAC fino (CEL por tool, basado en `workspace.groups`) es la diferencia entre
"gateway que deja pasar si tienes JWT válido" y "gateway con control granular por
herramienta". El módulo que lo implementa está marcado explícitamente como futuro.

**Modo de fallo:** El sistema se despliega creyendo tener RBAC fino. En producción,
`workspace.groups` es siempre vacío. Todas las policies CEL que lo referencian
retornan `false` (tool bloqueada para todos) o el gateway hace fallback permisivo.
Ambos son peores que no tener el módulo.

**Mitigación:** Antes de v1.x GA, definir el contrato de `workspace_groups.rs`
como ADR con estado `Proposed`. Si no se implementa para v1.x, el diagrama debe
reflejar la limitación explícitamente y el RBAC fino debe marcarse como opt-in
desactivado por defecto, no como feature activa.

---

#### FM-03 · Concurrencia de escritura en el Knowledge Bridge

**Fuente:** `learning_protocol_kdb.mermaid`, `five_pipelines_overview.mermaid`.

El `learning-protocol` puede ser disparado por cualquier agente. Los diagramas no
describen mecanismo de serialización para escrituras concurrentes a `FINDINGS.md`,
`learning_log.md`, ni al KDB. `swarm-anti-drift` se menciona como cross-cutting
pero sin protocolo de locking.

**Modo de fallo:** Dos sesiones paralelas de `software-archeologist` escriben a
`FINDINGS.md` simultáneamente. El archivo resultante tiene entradas duplicadas,
entrelazadas o truncadas. La KDB ingesta datos corruptos. El BM25+semántico indexa
ruido.

**Mitigación:** Definir un protocolo de escritura exclusiva para los artefactos
compartidos del Knowledge Bridge. La opción más simple: un lockfile por artefacto.
La opción correcta: un microservicio de ingesta (el `kdb-ingestor` ya existe —
usarlo como único punto de escritura, nunca append directo al archivo).

---

### P1 — Altos (degradan confianza o seguridad a mediana plazo)

#### FM-04 · Fork lock-in de AgentGateway

**Fuente:** `crisol_gateway.mermaid` nodo `BEARER` ("el fork crisol-* lee del
header alternativo — ADR crisol-018").

Crisol mantiene un fork de AgentGateway para soportar `X-Pomerium-Jwt-Assertion`
como bearer alternativo. Los forks de proyectos activos acumulan deuda de merge.

**Modo de fallo:** AgentGateway upstream hace un cambio de modelo de auth en v2.0.
El fork de Crisol queda 6 meses atrás. Los CVEs del upstream no se aplican. El
equipo de seguridad bloquea el despliegue.

**Mitigación:** Abrir un PR al AgentGateway upstream para soportar
`bearerHeaderName` configurable (es una feature razonable para contribuir). Si se
rechaza, documentar el fork como un riesgo en el ADR de Crisol y establecer una
cadencia de merge mensual.

---

#### FM-05 · El eval gate mide consistencia, no efectividad

**Fuente:** `skills_sync_eval_gate.mermaid` subgraph `EVAL`.

El eval gate usa un LLM para puntuar skills escritos para LLMs. El `score_skill`
compara old vs new con `evals.json`. Un skill que "engaña" al evaluador obtendrá
ACCEPT aunque sea peor en uso real.

**Modo de fallo:** Las skills evolucionan optimizadas para el evaluador Gemini. En
producción (con Claude como provider), se comportan diferente. La SPECIATE abre PRs
de "mejoras" que en realidad son regresiones.

**Mitigación:** Los `evals.json` deben incluir casos de prueba con outputs esperados
verificables (no solo scoring relativo). Añadir un porcentaje de casos que se
evalúen contra outputs humano-certificados. Al menos 2 de cada 10 evals deben ser
"ground truth", no A/B.

---

#### FM-06 · Gemini `text-embedding-004` como SPOF del KDB

**Fuente:** `learning_protocol_kdb.mermaid` nodo `GEM_AD`.

La búsqueda semántica del KDB depende de un modelo de embedding externo de Google.
No hay fallback a embeddings locales ni a BM25-only.

**Modo de fallo:** Google depreca `text-embedding-004` (ocurrió con `embedding-001`
en 2024). Todos los vectores existentes son incompatibles con el nuevo modelo. La
búsqueda semántica retorna resultados sin sentido hasta que se re-indexa todo el KDB
(potencialmente horas de proceso).

**Mitigación:** Almacenar el `model_name` y `model_version` junto a cada vector en
el schema `WikiPage`. Añadir un job de re-embedding incremental. Considerar un
fallback a BM25-only cuando el embedding externo falla (ya existe en la arquitectura,
solo falta el circuit breaker).

---

#### FM-07 · `continue-on-error: true` en el CI job de registro de MCP

**Fuente:** `crisol_gateway.mermaid` nodo `CI_GATE`.

```yaml
CI_GATE["CI job: crisol-register
  ...
  continue-on-error: true"]
```

Un fallo de registro silencioso significa que el catálogo cree que el MCP está
publicado, pero no lo está.

**Modo de fallo:** Un developer hace push a main. El job `crisol-register` falla
silenciosamente (timeout de red, token expirado). El PR al gateway nunca se abre.
El MCP no está disponible para los clientes IA. El desarrollador asume que está
activo. El equipo de QA reporta que la tool "no existe" dos semanas después.

**Mitigación:** El `continue-on-error` está justificado para no bloquear deploys de
servicios no relacionados con el gateway. Pero debe emitirse una alerta explícita
(GitHub Issue, notificación Slack) cuando el job falla. Actualmente solo emite
telemetría `mcp.register_deferred` — insuficiente.

---

#### FM-08 · v1.x declarado "closed" con deuda load-bearing en §7

**Fuente:** `README.md` §2.2 y §7.

El README declara el set de diagramas "closed" pero lista 10 mejoras, varias de
las cuales no son opcionales:

| Item §7 | ¿Es opcional? |
|---|---|
| #4 `infra/` en starters | **No** — `gitops_deployment.mermaid` asume su existencia |
| #5 Image promotion contract como ADR | **No** — sin ADR, el "retag, no rebuild" se viola en 6 meses |
| #6 Hotfix back-merge automation | **No** — manual = garantía de drift |
| #7 Sonar gate en PR CI | **No** — detectar en main es 3x más caro que en PR |
| #8 `pre-commit install` como parte de `cornerstone init` | **No** — sin esto, los gates locales son opt-in |

**Modo de fallo:** Se hace GA de v1.x. Los adopters descubren que el flujo de
deployment asume un directorio `infra/` que no existe. La image promotion se hace
rebuild en prod porque no hay ADR que lo prohíba. Los hotfixes dejan staging
desincronizado.

**Mitigación:** Reclasificar los items 4, 5, 6, 7 y 8 de §7 como **P0 para v1.x
GA**, no mejoras futuras. El set no está "closed" hasta que estas piezas existen.

---

#### FM-09 · Sin modelo de amenazas (STRIDE / MITRE)

**Fuente:** Todo el set. Ausencia.

El sistema maneja: OAuth tokens, JWTs con ES256, PATs de GitHub en Secret Manager,
API keys en `~/.cornerstone/credentials`, decompilación de binarios de terceros,
ingesta de código legacy potencialmente malicioso, LLMs con acceso a filesystem y
shell.

No hay un diagrama ni documento de threat modeling. Las alineaciones a ISO 27001 /
IEC 62443 mencionadas en el contexto corporativo no tienen ancla en el set.

**Modo de fallo:** Un auditor de seguridad rechaza el sistema para uso con datos
sensibles. No porque tenga vulnerabilidades confirmadas, sino porque no hay evidencia
de que se pensó sistemáticamente en ellas.

**Mitigación:** Añadir `threat_model.md` con STRIDE aplicado a: (1) el gateway
auth flow, (2) el bootstrap server, (3) el learning protocol (KDB como vector de
envenenamiento de datos), (4) el eval gate (prompt injection en skills).

---

### P2 — Medios (degradan operación a largo plazo)

#### FM-10 · Gates de pre-commit son opt-in encubierto

**Fuente:** `governance_gates.mermaid`, `starter_inheritance.mermaid` nodo `C_PRE`.

El starter genera `.pre-commit-config.yaml`, pero `pre-commit install` no se ejecuta
en `post_gen_project.py`. Un desarrollador que clona el repo sin este paso bypasea
`adr-gate`, `check_public_safety` y `hexagonal` silenciosamente.

**Mitigación:** Añadir `pre-commit install` al paso 6 de `post_gen_project.py`
(después de `git init`). El `cornerstone doctor --fix` también debe verificarlo.
El README §7 item #8 ya lo identifica — debe ser P0 para v1.x.

---

#### FM-11 · Telemetría: fire-and-forget sin buffer = datos de costo no confiables

**Fuente:** `telemetry_pipeline.mermaid` nodo `QUEUE` ("opcional · futuro").

El cliente de telemetría tiene timeout de 3 segundos y traga excepciones. Si el
receiver no responde, los eventos de `ci.run` y `skill.invoked` (con datos de costo
en USD) se pierden silenciosamente.

**Modo de fallo:** El equipo de plataforma intenta auditar el costo mensual de uso
de Claude/Gemini. Los datos de telemetría tienen huecos del 15-30% (pérdidas en
red lenta o receiver caído). El informe de costos es unreliable. Las decisiones de
budget se toman sobre datos incompletos.

**Mitigación:** Implementar el buffer local descrito como "opcional · futuro" antes
de v1.x si se usa telemetría para decisiones de presupuesto. Mínimo viable: escribir
eventos a un archivo JSONL local cuando el POST falla, con un job de retry al
levantar la próxima sesión.

---

#### FM-12 · Sin contrato de upgrade de starters/skills para proyectos existentes

**Fuente:** `cli_dual_mode.mermaid` (`R_SYNC`, `R_DOCTOR`), `skills_sync_eval_gate.mermaid`.

`cornerstone sync` actualiza skills del repositorio remoto. `cornerstone doctor`
repara `.mcp.json` y `.cornerstone`. Pero no hay contrato para: ¿qué pasa cuando
un starter cambia su estructura y un proyecto generado hace 8 meses corre `sync`?

**Modo de fallo:** Un proyecto `archaeology` generado en v1.0 corre `cornerstone sync`
después de que el starter `archaeology` migró de `squit_client` a `squit_v2`. El sync
actualiza los skills pero no los hooks, el `.mcp.json` sigue apuntando a la API
antigua. `cornerstone doctor` no detecta la inconsistencia porque no conoce la versión
del starter en el momento de generación.

**Mitigación:** Añadir `starter_version` al `.cornerstone` marker en el momento de
generación. `cornerstone doctor` debe comparar `starter_version` con la versión actual
disponible y advertir sobre migraciones pendientes.

---

#### FM-13 · Flujo de onboarding (Device Flow) tiene rama manual insegura

**Fuente:** `device_enrolement.mermaid` rama "Flujo Manual".

El flujo manual muestra el API Key en pantalla para que el usuario lo pegue. En
entornos de terminal compartida (pair programming, SSH con grabación, CI runner mal
configurado), el API Key es visible.

**Mitigación:** El flujo manual debe mostrar el API Key solo una vez, durante 30
segundos, con instrucción de no guardarlo en historial. Añadir un warning explícito
sobre entornos compartidos. Priorizar el flujo automático (callback) como único
path en v1.x.

---

#### FM-14 · ADR-0063 acopla el contrato de registro MCP a una implementación

**Fuente:** `README.md` §7 item #2, `crisol_gateway.mermaid` nodo `CI_GATE`.

ADR-0063 nombra a `crisol-gateway` directamente. ADRs son inmutables. Si la
comunidad adopta un gateway diferente (o si Crisol cambia su API de registro),
el ADR queda desactualizado sin mecanismo de corrección.

**Mitigación:** El README §7 ya describe el plan correcto (ADR-NNNN que supercede
ADR-0063). Esto debe ejecutarse **antes de v1.x GA**, no después — una vez que hay
proyectos generados que referencian ADR-0063 en sus logs, el costo de la migración
sube.

---

### P3 — Bajos (degradan ergonomía, aceptables en v1.x)

#### FM-15 · SPECIATE puede generar PR spam en `agents_repo`

**Fuente:** `skills_sync_eval_gate.mermaid` nodo `SPECIATE`.

Un upgrade de skills con `--upgrade` en 50 proyectos simultáneos puede abrir 50 PRs
de especiación contra `deagentic/cornerstone-agents` si el mismo skill cambia.

**Mitigación:** El SPECIATE debe verificar PRs abiertos existentes antes de abrir uno
nuevo (idempotencia, similar a la que ya existe en el flujo de registro de MCPs).

---

#### FM-16 · Circuit breaker de learning-protocol en 3 iteraciones es agresivo

**Fuente:** `learning_protocol_kdb.mermaid` nodo `CB`.

Tres iteraciones entre agentes sin acuerdo redirige al usuario. En análisis complejos
de sistemas legacy, 3 rondas de debate entre `software-archeologist` y
`characterization-tester` puede ser normal.

**Mitigación:** Hacer el threshold configurable por tipo de tarea. Default: 3. Para
tareas de arqueología: 5-7.

---

#### FM-17 · TLS chain requirement es un footgun silencioso

**Fuente:** `crisol_gateway.mermaid` nodo `TLS_NOTE`.

El diagrama advierte que "varios clientes MCP fallan en silencio si la cadena está
incompleta". No hay validación automatizada del cert chain en el flujo de despliegue.

**Mitigación:** Añadir un check de `cornerstone doctor` que valide la cadena TLS
del gateway con `ssl.get_server_certificate()` y verifique intermediates. Un solo
comando que detecta el problema antes de que fallen los clientes.

---

## Resumen ejecutivo

| Severidad | Cantidad | Top riesgo |
|---|---|---|
| P0 Crítico | 3 | FM-01 (server no deployable), FM-02 (RBAC fino es vaporware), FM-03 (KDB concurrente) |
| P1 Alto | 6 | FM-04 (fork lock-in), FM-05 (eval oracle), FM-06 (Gemini SPOF), FM-07 (register silencioso), FM-08 (deuda P0 en §7), FM-09 (sin threat model) |
| P2 Medio | 5 | FM-10…FM-14 |
| P3 Bajo | 3 | FM-15…FM-17 |

## Acciones de mitigación antes de v1.x GA

Ordenadas por impacto / esfuerzo:

1. **[1 semana]** Publicar `cornerstone_server.mermaid` + `docker-compose.yml` de referencia. Sin esto, el onboarding es ficción.
2. **[1 semana]** Reclasificar §7 items 4, 5, 6, 7, 8 como requisitos de v1.x, no mejoras.
3. **[2 días]** Añadir `pre-commit install` a `post_gen_project.py` paso 6.
4. **[2 días]** Añadir alerta explícita (GitHub Issue o notificación) cuando `crisol-register` CI falla, en lugar de solo telemetría silenciosa.
5. **[1 día]** Crear `threat_model.md` mínimo con STRIDE en los 4 flujos críticos.
6. **[1 semana]** Crear ADR-NNNN que supercede ADR-0063 (protocolo de registro genérico).
7. **[2 días]** Definir protocolo de escritura serializada para el Knowledge Bridge (lockfile o kdb-ingestor como único punto de entrada).
8. **[1 sprint]** Implementar `workspace_groups.rs` o documentar explícitamente que RBAC fino no está disponible en v1.x y el gateway opera en modo coarse-only.

---

*Documento generado por ejercicio de pre-mortem — 2026-05-14.*
*Para discusión en equipo. No es una lista de bugs — es una hipótesis de fracasos a prevenir.*
