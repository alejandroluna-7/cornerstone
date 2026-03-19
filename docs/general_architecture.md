# Arquitectura General — Cornerstone

> Este documento describe la arquitectura del ecosistema Cornerstone: el template, los proyectos que genera, los servicios que los soportan, y los flujos de datos entre ellos.
>
> Los diagramas reflejan el estado actual. Para la visión futura ver [future.md](future.md).

---

## Diagrama de alto nivel

```mermaid
graph TB
    subgraph template["deagentic/cornerstone (template)"]
        CJ[cookiecutter.json\nvariables]
        HOOK[post_gen_project.py\nhook de generación]
    end

    subgraph project["Proyecto generado (por equipo)"]
        direction TB
        INSTR[Instrucciones de agente\nAGENTS.md · CLAUDE.md · GEMINI.md]
        SKILLS[.agents/skills/\n21 skills · 7 dominios]
        TOOLS[tools/\nADR gate · discovery · emit_ci]
        TEL[.telemetry/\nSDK de observabilidad]
        CI[.github/workflows/ci.yml\nADR gate · tests · telemetría]
        ENV[.env\nvariables de entorno]
    end

    subgraph services["Servicios centrales"]
        OBS["Observability Service\nFastAPI + PostgreSQL\nVPS-IP-REDACTED:8000"]
        SQUIT["SQUIT MCP\nsquit-mcp.deacero.us\n5.7M objetos SQL legacy"]
    end

    subgraph sync["Sincronización"]
        SYNC[sync_agents.sh\nUserPromptSubmit hook\n24h throttle]
    end

    CJ --> HOOK
    HOOK -->|genera| project

    SYNC -->|gh CLI pull| template
    SYNC -->|actualiza| SKILLS

    TEL -->|fire-and-forget\nsi AGENTIC_TELEMETRY_URL set| OBS
    CI  -->|ci.run event| OBS
    TOOLS -->|SQUIT_API_KEY| SQUIT

    CLI["cornerstone CLI\nreport · status · deploy · sync · graph"]
    OBS -->|GET /v1/summary| CLI
```

---

## Componentes

### 1. Template (deagentic/cornerstone)

El repositorio es la fuente de verdad del ecosistema. Contiene:

- **`cookiecutter.json`** — 11 variables prompts al scaffoldear (nombre, rutas, API keys)
- **`hooks/post_gen_project.py`** — ejecuta post-generación: parchea placeholders en archivos `_copy_without_render`, emite evento `project.generated` si hay telemetría configurada
- **`{{cookiecutter.project_slug}}/`** — blueprint del proyecto: todos los archivos que se copian/renderizan al generar

### 2. Proyecto generado

Cada equipo genera su proyecto una vez con `cookiecutter gh:deagentic/cornerstone`. El resultado es un repositorio Python con:

#### Instrucciones de agente (multi-plataforma)
| Archivo | Plataforma |
|---|---|
| `CLAUDE.md` | Claude Code (CLI) |
| `AGENTS.md` | Todos los agentes — fuente de verdad |
| `GEMINI.md` | Gemini CLI |
| `.cursorrules` | Cursor IDE |

Todos los archivos de instrucción importan `AGENTS.md` como fuente única de verdad.

#### Skills (`.agents/skills/`)
21 skills organizados en 7 dominios. Cada skill es un archivo `SKILL.md` con frontmatter YAML (`name`, `description`) y protocolo de ejecución para el agente.

```
.agents/skills/
├── core/               learning-protocol, tool-writer
├── software/
│   ├── architecture/   architect, adr-writer, decision-logger
│   ├── discovery/      software-archeologist, retro-engineer, unknown-domain-protocol
│   └── quality/        bdd-writer, code-reviewer
├── infrastructure/     database-expert, gitops-expert
├── security/           security-expert
├── design/             ux-expert
└── hardware/           embedded, hardware-analyst, smart-card,
                        serial, usb-hid, bluetooth, nfc-rfid
```

#### Tools (`tools/`)
```
tools/
├── check_adr_gate.py        ← ADR gate (CI enforcement)
├── emit_ci_event.py         ← emite ci.run al servicio de observabilidad
├── sync_agents.sh           ← sincroniza skills desde deagentic/cornerstone
└── software/discovery/      ← 17 herramientas de análisis de código legacy
    ├── squit_client.py      ← cliente SQUIT MCP
    ├── sql_topology.py      ← grafo de dependencias SQL
    ├── call_tree.py         ← árbol de llamadas
    ├── sql_logic_parser.py  ← parser de lógica en SPs
    └── ...
```

#### SDK de Telemetría (`.telemetry/`)
```python
from .telemetry import send_event, skill_span, tool_span, track_knowledge_created

# fire-and-forget — nunca bloquea, nunca lanza excepciones
# no-op si AGENTIC_TELEMETRY_URL no está configurado
```

Módulos:
- `client.py` — send_event, is_telemetry_enabled
- `decorators.py` — @skill_span, @tool_span
- `schema.py` — definiciones de los 6 tipos de evento
- `cost_rates.py` — tabla de precios Claude + Gemini → USD
- `otel.py` — bridge OpenTelemetry/OpenLLMetry (opcional)

### 3. CI/CD Pipeline

```mermaid
graph LR
    PR[Push / PR] --> ADR{ADR gate\ncheck_adr_gate.py}
    ADR -->|falla| BLOCK[❌ merge bloqueado]
    ADR -->|pasa| TEST[Tests + Lint\npytest · ruff · mypy]
    TEST --> EMIT[emit_ci_event.py\nci.run → Observability]
```

El ADR gate verifica que cualquier cambio en `<library_path>/<package_name>/` esté acompañado de un nuevo `ADR-*.md`. Bypass con `[skip-adr]` en el mensaje de commit para fixes triviales.

### 4. Servicio de Observabilidad

Microservicio central FastAPI + PostgreSQL para visibilidad cross-team del uso de agentes IA.

**Deployment:** `VPS-IP-REDACTED:8000` (Docker, mismo servidor que code-server)

**6 tipos de evento:**

| Evento | Cuándo |
|---|---|
| `project.generated` | Al correr `cookiecutter gh:deagentic/cornerstone` |
| `skill.invoked` | Cuando un agente activa un skill |
| `tool.executed` | Cuando se ejecuta una herramienta de `tools/` |
| `ci.run` | Al finalizar cada run del CI pipeline |
| `knowledge.created` | Cuando se crea un ADR, skill, o doc de conocimiento |
| `knowledge.used` | Cuando se lee/usa un artifact de conocimiento |

**Schema:** Una sola tabla `events` con payload `JSONB` + vista materializada `mv_summary` para dashboards.

**API:**
```
POST /v1/events          ← ingest (usado por SDK y emit_ci_event.py)
GET  /v1/events          ← query con filtros
GET  /v1/summary         ← métricas agregadas (skills top, costo por modelo, CI stats)
GET  /health             ← health check
```

**CLI:**
```bash
cornerstone report summary --url $AGENTIC_TELEMETRY_URL
cornerstone report cost    --url $AGENTIC_TELEMETRY_URL --group-by model
cornerstone report events  --url $AGENTIC_TELEMETRY_URL --event-type skill.invoked
```

### 5. SQUIT MCP

Servicio de búsqueda semántica sobre 5.7 millones de objetos SQL legacy de DeAcero (stored procedures, vistas, funciones, tablas).

- **URL:** `https://squit-mcp.deacero.us/mcp`
- **Auth:** `SQUIT_API_KEY` (header `X-API-Key`)
- **Tools expuestos:** `squit_search`, `squit_get_code`, `squit_dependencies`
- **Cliente:** `tools/software/discovery/squit_client.py`

### 6. Sync de Skills

```mermaid
sequenceDiagram
    participant C as Claude Code
    participant H as UserPromptSubmit hook
    participant S as sync_agents.sh
    participant G as deagentic/cornerstone

    C->>H: primer prompt de la sesión
    H->>S: bash tools/sync_agents.sh
    S->>S: leer .agents/.last_sync
    alt < 24h desde último sync
        S-->>H: exit 0 (silencioso)
    else > 24h o primer run
        S->>G: gh repo clone --depth=1
        G-->>S: skills actualizados
        S->>S: rsync .agents/skills/
        S->>S: escribir timestamp
        S-->>H: "Skills synced"
    end
    H-->>C: continúa normalmente
```

**Prerequisito:** `gh auth login` — el sync requiere acceso autenticado a GitHub para repos privados.

**Force sync:** `bash tools/sync_agents.sh --force`

---

## Variables de entorno

Todas las variables están documentadas en `.env.example`. El `.env` generado incluye los valores del cookiecutter pre-llenados.

| Variable | Requerida | Descripción |
|---|---|---|
| `SQUIT_API_KEY` | Para SQUIT | API key de búsqueda semántica SQL |
| `AGENTIC_TELEMETRY_URL` | Para telemetría | URL del Observability Service |
| `AGENTIC_TELEMETRY_DEBUG` | Opcional | `1` para logs de telemetría en stderr |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | Opcional | Override del endpoint OTLP |

---

## Flujos de datos principales

```mermaid
flowchart LR
    DEV[Developer\n+ AI Agent] -->|cookiecutter| GEN[Proyecto\ngenerado]
    DEV -->|usa skill| SKILL_EV[skill.invoked]
    DEV -->|corre tool| TOOL_EV[tool.executed]
    DEV -->|crea ADR| KNO_EV[knowledge.created]
    DEV -->|push/PR| CI_EV[ci.run]

    SKILL_EV & TOOL_EV & KNO_EV & CI_EV -->|AGENTIC_TELEMETRY_URL| OBS[(Observability\nService)]

    OBS -->|cornerstone report| DASH[Dashboard\n+ CLI]

    DEV -->|SQUIT_API_KEY| SQUIT[(SQUIT MCP\n5.7M SQL objects)]
```

---

## Soporte multi-plataforma de agentes

Cornerstone está diseñado para funcionar con cualquier plataforma de agentes IA:

| Plataforma | Archivo de instrucciones | Estado |
|---|---|---|
| Claude Code | `CLAUDE.md` → `AGENTS.md` | ✅ Primario |
| Gemini CLI | `GEMINI.md` → `AGENTS.md` | ✅ Soportado |
| Cursor | `.cursorrules` → `AGENTS.md` | ✅ Soportado |
| Cualquier agente | `AGENTS.md` | ✅ Agnóstico |
