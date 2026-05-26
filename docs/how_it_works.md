<!-- [skip-adr] conceptual overview — not an architectural decision -->
# Cómo funciona Stoneworks

> Una introducción al ecosistema para cualquier persona — sin asumir conocimiento técnico previo.

---

## El problema que resuelve

Imagina que tienes una empresa constructora donde los trabajadores son agentes de IA. Cada vez que llega un proyecto nuevo, necesitas:

- Armar un taller con las herramientas correctas para ese tipo de trabajo
- Darle a cada agente las habilidades que el proyecto requiere
- Saber qué está haciendo cada agente y cuánto cuesta
- Asegurarte de que lo que aprenden en un proyecto no se pierda cuando termina

Hacer eso manualmente para cada proyecto no escala. Stoneworks es la infraestructura que lo automatiza.

---

## Los tres componentes principales

### ⬡ CornerStone — *El que arma los talleres*

[`deagentic/cornerstone`](https://github.com/deagentic/cornerstone) · [`deagentic/cornerstone-agents`](https://github.com/deagentic/cornerstone-agents)

Cuando llega un proyecto nuevo, CornerStone lo prepara todo:

```bash
cornerstone new
```

Ese comando genera un proyecto completo con:
- Las instrucciones para los agentes (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`)
- Las habilidades necesarias para ese tipo de trabajo (desde `cornerstone-agents`)
- El ADR gate que bloquea decisiones sin documentar
- La telemetría conectada a Lodge
- La conexión a los servicios de conocimiento (Keystone)

Es el punto de entrada de todo proyecto agéntico. Sin CornerStone, cada equipo reinventaría la infraestructura desde cero.

---

### 🏛️ Lodge — *El director de la empresa*

[`deagentic/lodge`](https://github.com/deagentic/lodge) es la **oficina central** del ecosistema — FastAPI + PostgreSQL, arquitectura hexagonal, GitHub OAuth Device Flow.

| Responsabilidad | API / Tool MCP |
|---|---|
| Registro de proyectos | `POST /api/v1/projects/init` · `lodge_register_project` |
| RBAC | `POST /api/v1/rbac/grants` · roles admin/user |
| Catálogo MCP | `POST /api/v1/mcp/register` · `lodge_list_mcp_catalog` |
| FinOps | `GET /api/v1/finops/burn-rate` · `lodge_get_finops_summary` |
| Grafo de dependencias | `lodge_get_dependency_graph` · frontend D3.js |
| Observabilidad (eventos) | `POST /api/v1/events` — absorbió `cornerstone-observability` |
| Webhooks inbound | GitHub PR merged · SonarQube · CI passed |
| Webhooks outbound | `lodge.project.registered` · `lodge.finops.budget_alert` · `lodge.mcp.audit_failed` |
| Frontend dashboard | `/ui` — health, spend, proyectos, catálogo MCP, RBAC |

```bash
cornerstone login --lodge-url http://localhost:8000
cornerstone project init --name "my-service"
cornerstone mcp add lodge --url http://localhost:8000/mcp
```

Lodge reemplazó a CRISOL (`crisol-gateway`). Toda telemetría que antes iba a `cornerstone-observability` ahora va a Lodge.

> **Nota arquitectónica:** La arquitectura propuesta en `proposed_architecture/crisol_gateway.mermaid` describía un modelo más complejo: Pomerium como auth proxy, AgentGateway con políticas CEL por tool, y routing path-based (`/github`, `/bigquery`, `/context`). Lodge tomó un camino más pragmático — GitHub OAuth Device Flow y un único endpoint MCP con catálogo en base de datos — priorizando governance y FinOps sobre el modelo de seguridad por capas. Ver [ADR-0089](https://github.com/deagentic/cornerstone/blob/main/docs/adr/ADR-0089-lodge-platform-server.md).

---

### 🔑 Keystone — *El bibliotecario inteligente*

[`deagentic/keystone`](https://github.com/deagentic/keystone) · corpus: `deacero-context`

Keystone es el servidor MCP de conocimiento del ecosistema. Cuando un agente necesita contexto:

```
¿Cómo funciona el proceso de facturación?
¿Cuáles son las reglas de negocio de inventario?
¿Qué decidimos la última vez sobre este módulo?
¿Qué otros documentos están relacionados con este ADR?
```

No es solo un buscador de archivos. Keystone combina tres capacidades:

| Capacidad | Cómo funciona |
|---|---|
| **Búsqueda híbrida** | BM25 (léxica) + embeddings Gemini (semántica) fusionados con Reciprocal Rank Fusion — encuentra por palabras exactas *y* por significado |
| **Grafo de WikiLinks** | Navega relaciones entre páginas (`[[WikiLink]]`) con BFS confidence-weighted — descubre conocimiento relacionado sin saber exactamente qué buscar |
| **Autorización por scope** | `team` / `project` / `org` — cada página tiene un nivel de visibilidad, validado server-side desde la identidad del agente |

Sus 6 herramientas MCP:

- `kdb_search` — búsqueda híbrida por query
- `kdb_get_project_context` — todo el contexto de un proyecto específico
- `kdb_get_org_adr` — ADRs organizacionales
- `kdb_list_patterns` — patrones de adopción por stack/fingerprint
- `kdb_get_related` — navegación del grafo de WikiLinks
- `kdb_ingest` — añadir nueva página al corpus

```
deacero-context (archivos .md, Obsidian-compatible)
        ↕ indexa, busca, sirve
    Keystone (servidor MCP, hexagonal, thread-safe)
        ↓ 6 tools MCP
  agentes en cualquier proyecto
```

Keystone absorbió `context-mcp` (el backend MCP anterior) y `knowledge-base` (el repositorio de conocimiento anterior).

---

## Las habilidades — [`cornerstone-agents`](https://github.com/deagentic/cornerstone-agents)

Las habilidades son archivos de instrucciones que le dicen a un agente cómo comportarse en un dominio específico. Se organizan en tres capas:

```
cornerstone-agents/
├── common/          ← siempre presentes en todo proyecto
│   ├── adr-writer        ← documenta decisiones arquitectónicas
│   ├── architect         ← diseña sistemas
│   ├── bdd-writer        ← escribe specs verificables
│   ├── tech-lead         ← intake de historias y criterios de aceptación
│   ├── tdd-developer     ← ciclo Red→Green→Refactor
│   ├── code-reviewer     ← revisión de código
│   └── qa-validator      ← validación pre-merge
│
├── capabilities/    ← se activan según el tipo de proyecto
│   ├── archaeology/      ← análisis de sistemas legacy
│   ├── server/           ← APIs, MCP servers, arquitectura hexagonal
│   ├── cli/              ← herramientas de línea de comandos
│   ├── frontend/         ← interfaces de usuario
│   ├── hardware/         ← embedded, serial, USB-HID
│   └── pipeline/         ← Kedro, dbt, data lineage
│
└── integrations/    ← emergen de combinar capacidades
    ├── server+pipeline/
    └── archaeology+pipeline/
```

Cada skill tiene tres artefactos:

| Artefacto | Propósito |
|---|---|
| `SKILL.md` | Las instrucciones — cómo se comporta el agente |
| `soul.md` | Los invariantes — lo que nunca puede cambiar sin un ADR |
| `evals/evals.json` | Los tests — casos que verifican que el skill funciona |

---

## Los 5 pipelines agénticos

Todo proyecto generado con Cornerstone está estructurado para ejecutar estos flujos:

```
Sistema Legacy
      │
      ▼
1. ARCHAEOLOGY
   software-archeologist analiza el sistema con SQUIT MCP
   → execution graph, inventario de APIs, hallazgos documentados

      │
      ▼
2. DOCUMENTATION
   adr-writer y decision-logger capturan lo aprendido
   → ADRs, knowledge bridge, learning log

      │
      ▼
3. ARCHITECTURE
   architect diseña la solución moderna
   → ADRs de target, .feature files, diagramas

      │
      ▼
4. RE-IMPLEMENTATION
   tdd-developer y database-expert construyen
   → código, tests, pipelines dbt/Kedro

      │
      ▼
5. TDD+BDD DREAM TEAM
   tech-lead → bdd-writer → tdd-developer → code-reviewer → qa-validator
   → AC verificados, cobertura ≥ 100%, qa-validator sign-off

      │
      ▼
Sistema Moderno (GCP)
```

---

## El Protocolo de Aprendizaje

Los agentes tienen amnesia entre sesiones. Lo que descubren en una conversación desaparece cuando termina — a menos que lo escriban.

El Protocolo de Aprendizaje es la regla que evita que el equipo empiece desde cero cada vez:

> **Si aprendes algo útil, escríbelo en el repo antes de que se te olvide.**

### El flujo

```
Agente descubre algo importante
          │
          ▼
1. FINDINGS.md          → hallazgo en bruto (formato F-XXX, inmediato)
          │
          ▼ (verificado)
2. run_context.md       → hecho confirmado
          │
          ▼ (si es reutilizable)
3. knowledge/           → conocimiento generalizado del proyecto
          │
          ▼ (si es genérico para cualquier proyecto)
4. PR a cornerstone-agents → disponible en todo el ecosistema
          │
          ▼ (si implica una decisión)
5. ADR                  → decisión auditada y trazada
```

### Reglas críticas

- **No duplicar** — antes de crear un skill o herramienta nueva, verificar que no exista ya en `AGENTS.md` o en el índice de tools
- **No bucles infinitos** — si dos agentes llevan más de 5 iteraciones sin resolver algo, escalan al humano
- **Generalizar siempre** — un aprendizaje útil solo para este proyecto que puede ser genérico, sube a `cornerstone-agents` como PR

### El registro

Cada invocación del protocolo genera una entrada en `docs/knowledge/learning_log.md`:

```markdown
## [2026-05-23] Learning: sp_calcular_precio es el punto central de precios

- **Trigger**: descubierto durante archaeology de order-entry
- **Action**: documentado en FINDINGS.md F-042, promovido a run_context.md
- **Impact**: todos los agentes futuros conocen este SP antes de tocar el módulo de precios
```

---

## Coordinación multi-agente

Los proyectos complejos usan dos agentes trabajando en paralelo:

| Agente | Dominio |
|---|---|
| **Claude** | Arquitectura, ADRs, decisiones estratégicas |
| **Gemini** | Implementación, tests, cobertura, trabajo repetitivo |

Se coordinan a través de un archivo compartido (`SYNC.md`) — un pizarrón donde cada uno escribe qué hizo y qué falta. Cuando trabajan más de dos agentes, el skill `swarm-anti-drift` previene que los equipos se desincronicen.

---

## El ciclo completo

```
cornerstone new
      │ genera taller con skills + telemetría + conexiones
      ▼
Agentes trabajan
      │ cada hallazgo → Protocolo de Aprendizaje
      │ cada decisión → ADR
      │ cada ejecución → Lodge (observabilidad)
      ▼
cornerstone sync
      │ actualiza skills desde cornerstone-agents
      │ eval gate protege contra regresiones
      ▼
cornerstone status
      │ salud del entorno
      ▼
Lodge dashboard
      └── costos · CI pass rate · skills más usados
```

---

*Para el detalle técnico completo: [`docs/general_architecture.md`](general_architecture.md)*
*Para el roadmap: [`docs/future.md`](future.md)*
*Lodge: [`deagentic/lodge`](https://github.com/deagentic/lodge) · Keystone: [`deagentic/keystone`](https://github.com/deagentic/keystone)*
