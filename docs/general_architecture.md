# Arquitectura General — Cornerstone

> Cornerstone es el scaffold de infraestructura agentic de DeAcero. Este documento describe sus componentes, cómo encajan entre sí, y cómo se integran con la Plataforma de Datos y Analítica del grupo.
>
> Para la visión futura y el roadmap ver [future.md](future.md).
> Para la referencia completa de comandos CLI ver [cli_reference.md](cli_reference.md).
> Para la guía de adopción brownfield ver [adopt.md](adopt.md).

---

## Posición en el ecosistema DeAcero

```mermaid
graph TB
    subgraph deacero["Plataforma de Datos y Analítica — DeAcero"]
        direction TB
        subgraph legacy["Sistemas Legacy"]
            SQL["250+ instancias SQL Server\n2005-2019"]
            APPS["65 sistemas\n~13M líneas C#/VB.NET"]
            BB["645 repos Bitbucket\n47 proyectos"]
        end

        subgraph modern["Plataforma Moderna (GCP)"]
            BQ["BigQuery\nDWH central"]
            DBT["dbt\nSilver/Gold"]
            ALDB["AlloyDB ODS\n769 tablas"]
            COMP["Cloud Composer 2\nOrquestación"]
        end

        subgraph agents["Capa Agentic (F3 target)"]
            CS["⬡ Cornerstone\nScaffold + Skills + Telemetría"]
            SQUIT_SVC["SQUIT MCP\n5.7M objetos SQL"]
            OBS["Observability Service\nFastAPI + PostgreSQL"]
        end
    end

    legacy -->|Archaeology Pipeline| CS
    CS -->|modernización guiada| modern
    CS -->|telemetría de agentes| OBS
    CS -->|búsqueda semántica| SQUIT_SVC
```

---

## Los 7 Pilares de Cornerstone

La arquitectura de Cornerstone se fundamenta en siete pilares estratégicos que garantizan la escalabilidad, gobernanza y eficiencia de la ingeniería agentic en DeAcero:

1. **La Herramienta Central: Dual-Mode CLI y Servidores MCP**: Operación dual como generador de proyectos (Factory Mode) y herramienta de runtime, con integración nativa al ecosistema Model Context Protocol (**ADR-0025**, **ADR-0024**).
2. **Estructura del Código: Arquitectura Hexagonal**: Adopción de patrones de diseño que separan la lógica de negocio de los agentes y la infraestructura, facilitando la mantenibilidad y evolución tecnológica (**ADR-0013**).
3. **Gobernanza y "Quality Gates"**: Aplicación rigurosa de controles de calidad (ADR Gate, Atomic Commits, SemVer Agentic) para asegurar la integridad del ciclo de vida del software (**ADR-0007**, **ADR-0021**, **ADR-0014**, **ADR-0020**, **ADR-0022**).
4. **Inteligencia Artificial como Código (Prompts as Code)**: Tratamiento de prompts y skills como activos de software versionables, testeables y documentados (**ADR-0021**, **ADR-0018**).
5. **Telemetría y Observabilidad Centralizada**: Visibilidad total sobre el comportamiento, costos y efectividad de los agentes mediante instrumentación "fire-and-forget" (**ADR-0001** a **ADR-0003**).
6. **El Oráculo Central: graph-service MCP**: Centralización del descubrimiento de servicios y conocimiento distribuido a través de una interfaz MCP unificada (**ADR-0010**).
7. **TDD+BDD Dream Team**: El equipo de desarrollo agentic que garantiza calidad desde el inicio. Workflow mandatorio: tech-lead → bdd-writer → tdd-developer → code-reviewer → qa-validator (ADR-0039).

---

## Diagrama de componentes

```mermaid
graph TB
    subgraph template["cornerstone CLI (Factory Mode)"]
        CJ["cornerstone new\nselección de starter"]
        HOOK["post_gen_project.py\n.cornerstone marker"]
    end

    subgraph project["Proyecto generado (por equipo)"]
        INSTR["Instrucciones multi-plataforma\nAGENTS.md (router) · CLAUDE.md · GEMINI.md"]
        FRAGS[".agents/AGENTS.*.md\nFragmentos por capacidad"]
        SKILLS[".agents/skills/\nCopiado desde shared brain via sparse-checkout"]
        TOOLS["tools/\nADR gate · discovery · emit_ci"]
        TEL[".telemetry/\nSDK fire-and-forget"]
        CI[".github/workflows/ci.yml\nADR gate → tests → telemetría"]
        ENV[".env\nSQUIT_API_KEY · AGENTIC_TELEMETRY_URL"]
        RMCP[".mcp.json\nRuntime MCP Server"]
    end

    subgraph services["Servicios centrales"]
        OBS["Observability Service\nFastAPI + PostgreSQL\nVPS-IP-REDACTED:8000"]
        SQUIT["SQUIT MCP\nsquit-mcp.deacero.us\n5.7M objetos SQL legacy"]
        ATL["Atlassian MCP\nJira + Confluence\n117 espacios"]
    end

    subgraph sync["Sincronización automática"]
        SYNCH["sync_agents.sh\nUserPromptSubmit hook · 24h throttle\nRequiere: gh auth login"]
    end

    CJ --> HOOK
    HOOK -->|genera| project
    SYNCH -->|gh CLI pull · rsync| SKILLS
    SYNCH -.->|fuente| template

    TEL -->|AGENTIC_TELEMETRY_URL set| OBS
    CI  -->|ci.run event| OBS
    TOOLS -->|SQUIT_API_KEY| SQUIT

    CLI["cornerstone CLI (Runtime Mode)\nstatus · emit · eval · mcp"]
    OBS -->|GET /v1/summary| CLI
```

---

## Los 5 Core Pipelines

Cornerstone está estructurado alrededor de los 5 pipelines de agentic engineering de DeAcero:

```mermaid
graph TB
    subgraph arch["Team Arqueología"]
        direction LR
        L["Sistema\nLegacy"] --> A["1. ARCHAEOLOGY\nsoftware-archeologist\nretro-engineer\nSQUIT MCP"]
        A --> BW["2. BDD SPECS\nbdd-writer\ncharacterization-tester"]
        BW --> KB["docs/knowledge/\nKNOWLEDGE_BRIDGE.md"]
    end

    subgraph forward["Team Forward-TDD"]
        direction LR
        TL["3. TECH LEAD\nStory intake\nAC definition"] --> TD["4. TDD DEVELOPER\nRED → GREEN\nREFACTOR"]
        TD --> CR["5. CODE REVIEW\ncode-reviewer\nqa-validator"]
        CR --> M["Sistema\nModerno\n(GCP)"]
    end

    KB -->|"handoff:\n.feature files\ndomain knowledge"| TL
    A -->|"aprende de"| KB
    CR -->|"discrepancias"| KB
```

| Pipeline | Skill(s) activos | Herramientas | Artefactos de salida |
|---|---|---|---|
| **Archaeology** | software-archeologist, retro-engineer | squit_client, sql_topology, call_tree, decompiler_manager | executions-graph.dot, FINDINGS.md, BDD stubs |
| **Docs** | adr-writer, decision-logger, learning-protocol | sql_logic_parser, decision_extractor | ADRs, docs/knowledge/, learning_log.md |
| **Architecture** | architect, bdd-writer, code-reviewer | - | ADRs, .feature files, review reports |
| **Re-implementation** | tool-writer, database-expert, gitops-expert | kedro_lineage_builder, api_mapper | código, tests, pipelines dbt/Kedro |
| **TDD+BDD** | tech-lead, tdd-developer, qa-validator, bdd-writer, code-reviewer | - | AC verificados, test coverage ≥ 100%, qa-validator sign-off |

---

## Knowledge Bridge — Arqueología ↔ Forward-TDD

El starter `archaeology` y los starters de implementación comparten conocimiento a través de un protocolo formal:

| Artefacto | Produce | Consume |
|-----------|---------|---------|
| `.feature` files | Team arqueología (bdd-writer) | Team forward (tdd-developer — RED phase) |
| `docs/knowledge/glossary.md` | Ambos teams | Ambos teams |
| `docs/knowledge/data-models.md` | Arqueología | architect, tdd-developer |
| `docs/adr/` (legacy) | Arqueología | adr-writer (forward team) |
| `docs/knowledge/discrepancies.md` | Forward team | bdd-writer (rewrite specs) |

El mecanismo de sincronización es el skill `learning-protocol`. Ver `KNOWLEDGE_BRIDGE.md` en cada proyecto de arqueología generado.

---

## Componentes en detalle

### Cornerstone CLI (Factory Mode)

Fuente de verdad del ecosistema distribuido como paquete pip. Un equipo corre `cornerstone new` una sola vez para generar su proyecto con una arquitectura de modo dual guiada por el contexto (ADR-0025).

- **`cornerstone/data/starters/`** — Catálogo de starters ocultando a cookiecutter como motor interno.
- **`hooks/post_gen_project.py`** — post-generación: escribe el marker `.cornerstone`, parchea placeholders en `_copy_without_render` y genera el `.mcp.json` que conecta al agente con el Runtime MCP.

### Los 7 Starters

| Starter | Propósito | Stack |
|---|---|---|
| `base` | Proyecto genérico agentic con telemetría, ADR gate y skills comunes | — |
| `cli` | CLI dual-mode (Factory + Runtime) con entrypoint y adaptadores aislados | fastmcp |
| `mcp` | Servidor MCP puro, puertos y adaptadores, sin CLI | fastmcp |
| `api` | API REST (FastAPI) con arquitectura hexagonal, Alembic, dashboard HTML | FastAPI, SQLAlchemy, Alembic |
| `pipeline` | Pipeline de datos Kedro con exposición MCP — nodos son funciones puras, el catálogo maneja todo I/O, herramientas MCP envuelven KedroSession | Kedro 0.19, kedro-datasets, fastmcp |
| `archaeology` | Arqueología de sistemas legacy: retro-engineer, cobol-analyst, software-archeologist, KNOWLEDGE_BRIDGE.md y output/handoff/ pre-configurados | SQUIT client |
| `agents` | Repositorio de skills gobernado por Cornerstone — estructura `SKILL.md` + `soul.md` + `evals/evals.json` + ADR gate por skill (ADR-0054) | pytest |

Un starter adicional `common/` es un overlay que se superpone sobre cada starter para evitar
configuration drift en infraestructura compartida (telemetría, tools, CI). No es scaffoldeable
directamente.

**Ejemplos:**

```bash
cornerstone new --starter archaeology --name my-legacy-system
cornerstone new --starter pipeline    --name dbt-pipeline
cornerstone new --starter agents      --name my-skill-library
```

### Instrucciones de agente (multi-plataforma)

Cada archivo delega a `AGENTS.md` como fuente única de verdad:

| Archivo | Plataforma | Costo en tokens |
|---|---|---|
| `CLAUDE.md` | Claude Code CLI | Lean — importa AGENTS.md |
| `AGENTS.md` | Todos los agentes | Fuente de verdad completa |
| `GEMINI.md` | Gemini CLI | Lean — importa AGENTS.md |
| `.cursorrules` | Cursor IDE | Lean — importa AGENTS.md |

### Skills (`cornerstone-agents`) — 42 skills en taxonomía de 3 capas

Las skills viven en el repositorio compartido `deagentic/cornerstone-agents` y se sincronizan a `.agents/skills/` via `cornerstone sync`. La taxonomía tiene tres capas (ADR-0029):

```
cornerstone-agents/
├── common/                    ← siempre incluido en todos los proyectos
│   ├── adr-writer/
│   ├── architect/
│   ├── bdd-writer/
│   ├── code-reviewer/
│   ├── tech-lead/
│   ├── tdd-developer/
│   ├── qa-validator/
│   └── ... (16 skills)
│
├── capabilities/
│   ├── archaeology/           ← análisis de código legacy
│   │   ├── cobol-analyst/
│   │   ├── retro-engineer/
│   │   └── ... (6 skills)
│   ├── server/                ← backends, APIs, MCP servers
│   ├── frontend/              ← stitch/* skills de UI
│   ├── hardware/              ← embedded, serial, USB-HID, NFC...
│   └── pipeline/              ← Kedro, dbt, SQUIT-data (4 skills)
│
└── integrations/
    ├── server+pipeline/       ← emergente: Kedro MCP adapter
    └── archaeology+pipeline/  ← emergente: pipeline desde arqueología
```

Un proyecto declara sus capacidades en `.cornerstone`:
```json
{
  "capabilities": ["server", "archaeology"],
  "agents_ref": "main"
}
```

`cornerstone sync` resuelve automáticamente las integraciones aplicables y copia solo los skills relevantes.

Cada skill tiene tres artefactos:
```
.agents/skills/<nombre>/
├── SKILL.md      ← implementación: cómo se comporta (puede cambiar)
├── soul.md       ← especificación: qué debe ser siempre (requiere ADR para cambiar)
└── evals/
    └── evals.json ← casos de prueba que definen el comportamiento esperado
```

### Tools (`tools/`)

```
tools/
├── check_adr_gate.py       ← ADR gate (CI enforcement)
├── emit_ci_event.py        ← emite ci.run al Observability Service
├── sync_agents.sh          ← sincroniza skills desde deagentic/cornerstone
└── software/discovery/     ← 17 herramientas de análisis legacy
    ├── squit_client.py     ← cliente SQUIT MCP (búsqueda semántica SQL)
    ├── sql_topology.py     ← grafo de dependencias entre SPs
    ├── call_tree.py        ← árbol de llamadas desde entry points
    ├── sql_logic_parser.py ← extrae lógica de negocio de stored procedures
    ├── structure_mapper.py ← mapa de módulos y dependencias Python
    ├── api_mapper.py       ← inventario de llamadas a APIs externas
    ├── decompiler_manager.py ← gestiona ILSpy/CFR para .NET y Java
    └── ...
```

### SDK de Telemetría (`.telemetry/`)

```python
# fire-and-forget — nunca bloquea, nunca lanza excepciones
# no-op completo si AGENTIC_TELEMETRY_URL no está configurado
from .telemetry import send_event, skill_span, tool_span, track_knowledge_created
```

| Módulo | Propósito |
|---|---|
| `client.py` | `send_event()`, `is_telemetry_enabled()` |
| `decorators.py` | `@skill_span`, `@tool_span` — instrumentación con una línea |
| `schema.py` | Definiciones de los 6 tipos de evento |
| `cost_rates.py` | Tabla de precios Claude + Gemini → USD estimado |
| `otel.py` | Bridge OpenTelemetry/OpenLLMetry (opcional) |

### CI/CD Pipeline

```mermaid
graph LR
    PR["Push / PR"] --> ADR{"ADR gate\ncheck_adr_gate.py"}
    ADR -->|"library/*.py\nsin ADR nuevo"| BLOCK["❌ merge\nbloqueado"]
    ADR -->|"pasa\no [skip-adr]"| TEST["Tests + Lint\npytest · ruff · mypy"]
    TEST --> EMIT["emit_ci_event.py\nci.run → Observability"]
    EMIT --> DONE["✅"]
```

### Observability Service

Microservicio central para visibilidad cross-team del uso de agentes IA en DeAcero.

**Deployment:** `VPS-IP-REDACTED:8000` (Docker Compose — mismo servidor que code-server)

**6 tipos de evento y su semántica:**

| Evento | Cuándo | Datos clave |
|---|---|---|
| `project.generated` | `cornerstone new` | project_slug, python_version |
| `skill.invoked` | Agente activa un skill | skill_name, model, tokens, costo_usd |
| `tool.executed` | Se ejecuta una tool | tool_name, tool_path, duration_ms |
| `ci.run` | Finaliza un run de CI | adr_gate_passed, tests_passed, ref |
| `knowledge.created` | Se crea ADR, skill, o doc | kind, path |
| `knowledge.used` | Se lee un artifact de conocimiento | kind, path |

**Schema:** Tabla única `events` con payload `JSONB` (ADR-0002). Vista materializada `mv_summary` para dashboards.

**Multi-tenant:** Una instancia central. Cada proyecto se identifica por su `project_slug` único.

**CLI:**
```bash
cornerstone report summary  --url $AGENTIC_TELEMETRY_URL
cornerstone report cost     --url $AGENTIC_TELEMETRY_URL --group-by model
cornerstone report events   --url $AGENTIC_TELEMETRY_URL --event-type skill.invoked
```

### SQUIT MCP

Búsqueda semántica sobre **5.7 millones de objetos SQL legacy de DeAcero** (stored procedures, vistas, funciones, tablas de 250+ instancias SQL Server).

| Atributo | Valor |
|---|---|
| URL | `https://squit-mcp.deacero.us/mcp` |
| Auth | `SQUIT_API_KEY` (header `X-API-Key`) |
| Tools | `squit_search`, `squit_get_code`, `squit_dependencies` |
| Cliente | `tools/software/discovery/squit_client.py` |
| Infraestructura | Docker en `VPS-IP-REDACTED`, GCP credentials |

SQUIT es el habilitador del **Archaeology Pipeline**: permite encontrar stored procedures por significado de negocio ("cálculo de precio mínimo", "ajuste de inventario") sin conocer el nombre del objeto.

### Sync de Skills

El sync es automático al inicio de sesión MCP y también puede invocarse manualmente con `cornerstone sync`. Incluye un **eval gate** que protege los skills locales de regresiones (ADR-0029, ADR-0030):

```mermaid
sequenceDiagram
    participant A as Agente / MCP startup
    participant S as cornerstone sync
    participant R as cornerstone-agents repo
    participant G as eval_gate.py

    A->>S: cornerstone sync
    S->>R: git ls-remote (check HEAD, ~50ms)
    alt cache ya está en la última versión
        S-->>A: no-op silencioso
    else hay commits nuevos
        S->>R: git fetch --depth=1 + sparse-checkout
        R-->>S: SKILL.md actualizados
        loop por cada skill modificado
            S->>G: run_eval_gate(skill, old_version, new_version)
            alt nuevo gana en todos los evals
                G-->>S: ACCEPT → overwrite local
            else nuevo viola soul.md o regresa en evals
                G-->>S: REJECT → restaurar versión anterior
            else nuevo tiene behaviors nuevos no cubiertos
                G->>G: cornerstone new agent --eval-only
                G-->>S: SPECIATE → crear dos sub-agentes especializados
            end
        end
    end
```

**Selección de skills por capacidad:**
```bash
# Solo descarga common/ + capabilities/server/ + integrations/server+pipeline/
cornerstone sync --capabilities server,pipeline
```

### Evolución Agentic de Skills (ADR-0030)

Cornerstone trata los skills como organismos que evolucionan, no como archivos estáticos. El ciclo completo:

```mermaid
graph TB
    CREATE["cornerstone new agent &lt;nombre&gt;\ncrea SKILL.md + soul.md + evals"] --> PUSH
    PUSH["PR a cornerstone-agents"] --> SYNC
    SYNC["cornerstone sync\n(session start o manual)"] --> GATE

    GATE{"eval_gate.py\n¿El nuevo skill es mejor?"}

    GATE -->|"nuevo gana todos los evals"| ACCEPT["ACCEPT\noverwrite local"]
    GATE -->|"soul violation\no regresión sin behaviors nuevos"| REJECT["REJECT\nrestaurar versión anterior"]
    GATE -->|"old gana evals existentes\n+ new tiene behaviors nuevos"| SPECIATE

    SPECIATE["SPECIATE\ncornerstone new agent --evolve"]
    SPECIATE --> OLD_SUB["bdd-writer\n(behaviors A+B+C hardened)"]
    SPECIATE --> NEW_SUB["bdd-writer-extended\n(behaviors A+B+D)"]
```

**Los tres artefactos de un skill:**

| Artefacto | Rol | Quién lo cambia |
|---|---|---|
| `SKILL.md` | Implementación — instrucciones al agente | `cornerstone new agent` ó PR humano |
| `soul.md` | Especificación — invariantes no negociables | Solo con ADR aprobado |
| `evals/evals.json` | Contrato — casos de prueba | `cornerstone new agent --eval-only` |

**El modelo de especiación** evita que un skill generalista degrade con el tiempo. Cuando un candidato introduce behaviors genuinamente nuevos pero regresa en los existentes, se crean dos sub-agentes especializados — cada uno optimizado para su dominio — en lugar de elegir un ganador.

Ver el artículo completo: [Agentic Skill Evolution](knowledge/agentic-skill-evolution.md).

---

## Variables de entorno

Todas centralizadas en `.env`. El archivo se genera pre-llenado con los valores del cookiecutter.

| Variable | Requerida | Descripción |
|---|---|---|
| `SQUIT_API_KEY` | Para SQUIT | API key de búsqueda semántica SQL legacy |
| `AGENTIC_TELEMETRY_URL` | Para observabilidad | URL del Observability Service (`http://VPS-IP-REDACTED:8000`) |
| `AGENTIC_TELEMETRY_DEBUG` | Opcional | `1` para logs de telemetría en stderr |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | Opcional | Override del endpoint OTLP (si se usa el bridge OTel) |

---

## Flujos de datos

```mermaid
flowchart LR
    DEV["Developer\n+ AI Agent"] -->|cookiecutter| GEN["Proyecto\ngenerado"]
    DEV -->|activa skill| SK["skill.invoked"]
    DEV -->|corre tool| TL["tool.executed"]
    DEV -->|crea ADR| KN["knowledge.created"]
    DEV -->|push/PR| CI["ci.run"]
    DEV -->|busca SPs| SQ["SQUIT MCP\n5.7M objetos"]

    SK & TL & KN & CI -->|fire-and-forget\nsi URL set| OBS[("Observability\nService\nVPS-IP-REDACTED")]

    OBS -->|cornerstone report| DASH["CLI + Dashboard\ncosto por modelo\ntop skills\nCI pass rate"]
```

---

## Soporte multi-plataforma

| Plataforma | Archivo | Estado |
|---|---|---|
| Claude Code | `CLAUDE.md` → `AGENTS.md` | ✅ Primario |
| Gemini CLI | `GEMINI.md` → `AGENTS.md` | ✅ Soportado |
| Cursor | `.cursorrules` → `AGENTS.md` | ✅ Soportado |
| Cualquier agente | `AGENTS.md` | ✅ Agnóstico |

---

## MCPs disponibles en DeAcero

| MCP | Estado | Propósito en proyectos Cornerstone |
|---|---|---|
| SQUIT | ✅ Producción | Archaeology de SQL legacy |
| Atlassian (Jira + Confluence) | ✅ Producción | Contexto de decisiones, tickets, 117 espacios |
| AlloyDB (postgres-mcp) | ✅ Producción (WPC/CPFR) | Consulta ODS en tiempo real |
| BigQuery | 🔧 Por configurar | Acceso a DWH desde agentes |
| dbt | 🔧 Por configurar | Lineaje y operación de transformaciones |
| SQL Server | 🔧 Por configurar | Complemento a SQUIT para análisis directo |
| Airflow / Cloud Composer 2 | 🔧 Por configurar | Orquestación de pipelines |
| Dataplex | 🔧 Por configurar | Governance y catálogo de datos |
| gcloud | 🔧 Por configurar | Operaciones GCP desde agentes |

---

## Schema del marker `.cornerstone`

El archivo `.cornerstone` (JSON) en la raíz del proyecto es el marcador de runtime que
`detect_context()` busca para determinar el modo de operación del CLI.

```json
{
  "starter": "api",
  "capabilities": ["server", "archaeology"],
  "agents_repo": "https://github.com/deagentic/cornerstone-agents",
  "agents_ref": "main",
  "cornerstone_version": "0.45.1",
  "generated_at": "2026-01-15T10:30:00Z",

  "agent_provider": "claude",
  "agent_model": "claude-sonnet-4-6",
  "agent_fallback_enabled": false,

  "rtk": {
    "enabled": false,
    "version": null,
    "scope": "project",
    "install_method": null,
    "install_dest": "~/.local/bin/rtk"
  },

  "adoption_stage": "graduated"
}
```

| Campo | Requerido | Descripción |
|---|---|---|
| `starter` | Sí | Nombre del starter desde el que se generó el proyecto |
| `capabilities` | Sí | Lista de capacidades para `cornerstone sync` (e.g., `["server", "archaeology"]`) |
| `agents_repo` | Sí | URL del repositorio de skills (default: `deagentic/cornerstone-agents`) |
| `agents_ref` | Sí | Branch o tag del repositorio de skills |
| `cornerstone_version` | Sí | Versión de Cornerstone que generó o actualizó el proyecto |
| `generated_at` | Sí | Timestamp ISO 8601 de la última generación/init |
| `agent_provider` | No | Proveedor LLM activo: `claude` (default) o `gemini` |
| `agent_model` | No | Modelo LLM activo (default: `claude-opus-4-6`) |
| `agent_fallback_enabled` | No | Si se habilita el fallback automático entre proveedores |
| `rtk` | No | Configuración de RTK (ver [RTK Integration](rtk.md)) |
| `adoption_stage` | No | Solo en proyectos adoptados (brownfield). Valores: `pre-adoption`, `phase-4`, `phase-5`, `adr-enforced`, `coverage-enforced`, `graduated` |

**Prioridad de configuración de LLM** (ADR-0053):
1. Variables de entorno: `CORNERSTONE_AGENT_PROVIDER`, `CORNERSTONE_AGENT_MODEL`
2. Campos en `.cornerstone`: `agent_provider`, `agent_model`
3. Defaults: `claude`, `claude-opus-4-6`

Modificar via CLI (no editar manualmente):
```bash
cornerstone config --provider gemini --model gemini-2.5-pro
cornerstone config --fallback true
```

---

## Pipeline Starter — Kedro + MCP

El starter `pipeline` (ADR-0040) genera un proyecto Kedro con exposición MCP nativa:

- **`domain/`**: nodos Kedro — funciones puras `(inputs: dict) -> dict`, sin efectos de borde
- **`adapters/outbound/catalog.py`**: wrapper sobre `KedroDataCatalog` — toda I/O pasa por aquí
- **`adapters/outbound/runner.py`**: invoca `KedroSession` desde la capa de adaptadores
- **`adapters/inbound/mcp.py`**: expone `run_pipeline` y `list_datasets` como herramientas MCP
- **`pipeline_registry.py`**: registro de pipelines en el estilo Kedro estándar

**Variables adicionales del template:**

| Variable | Default | Descripción |
|---|---|---|
| `kedro_version` | `0.19` | Versión de Kedro a fijar en `pyproject.toml` |
| `bigquery_project` | `""` | ID del proyecto BigQuery para datasets GBQ |
| `graph_service_url` | `""` | URL del graph-service MCP para descubrimiento |

---

## Agents Starter — Repositorio de Skills

El starter `agents` (ADR-0054) genera un repositorio gobernado para almacenar y evolucionar
skills propios del equipo. Estructura generada:

```
<project-slug>/
├── skills/
│   └── <skill-name>/
│       ├── SKILL.md          ← instrucciones de comportamiento del agente
│       ├── soul.md           ← invariantes no negociables (requiere ADR para cambiar)
│       └── evals/
│           └── evals.json    ← casos de prueba del comportamiento esperado
├── tools/
│   ├── validate_skill.py     ← valida la estructura SKILL.md + soul.md
│   ├── validate_evals.py     ← ejecuta los casos de prueba en evals.json
│   ├── validate_paths.py     ← verifica rutas y referencias entre artefactos
│   └── adr_gate.py           ← ADR gate adaptado para cambios de soul.md
├── tests/
│   ├── test_validate_skill.py
│   ├── test_validate_evals.py
│   └── test_validate_paths.py
├── docs/adr/
├── AGENTS.md
└── .cornerstone
```

**CI enforcea:**
- Cada cambio a `soul.md` requiere un ADR en `docs/adr/`
- `validate_evals.py` corre en cada PR para detectar regresiones de comportamiento
- Los skills se sincronizan automáticamente a proyectos Cornerstone via `cornerstone sync`

---

## Adopción Brownfield — `cornerstone adopt`

El comando `cornerstone adopt` (ADR-0055) implementa un pipeline de 5 fases para migrar
proyectos existentes sin romperlos. Ver la documentación completa en [adopt.md](adopt.md).

**Fases del pipeline:**

```
Phase 1 — ARCHAEOLOGY (automático)
  detect.py analiza el árbol del proyecto
  Produce: lenguaje, frameworks, estado de tests, forma del CI, estilo de arquitectura

Phase 2 — TARGET DESIGN (automático)
  Mapea hallazgos → archetype objetivo (base/cli/api/pipeline/agents/mcp)
  Genera pasos ordenados y reversibles de migración

Phase 3 — HUMAN CHECKPOINT (interactivo)
  Muestra diff de estado actual vs. target
  El usuario aprueba / modifica / cancela
  Crea rama git: adopt/<project-name>

Phase 4 — PILOTADO + SWARM DE AGENTES (interactivo)
  Humano pilota paso a paso
  skill project-adopter orquesta agentes paralelos
  Gates en modo WARN (CI exitoso pero no bloqueante)

Phase 5 — APLICACIÓN DE GOVERNANCE (automático)
  Escribe el marker .cornerstone
  Gates gradúan: warn → enforce
```

**Gate Graduation** — estados en `.cornerstone.adoption_stage`:

| Stage | Gates en WARN | Gates en ENFORCE |
|---|---|---|
| `pre-adoption` | adr-gate, coverage-gate, gitops-gate, commit-gate | — |
| `phase-4` | adr-gate, coverage-gate, gitops-gate | — |
| `phase-5` | coverage-gate, gitops-gate | adr-gate |
| `adr-enforced` | coverage-gate, gitops-gate | adr-gate |
| `coverage-enforced` | gitops-gate | adr-gate, coverage-gate |
| `graduated` | — | Todos |

---

## RTK — Optimización de Tokens

RTK (Rust Token Killer, ADR-0058) es un proxy CLI que comprime la salida de herramientas
comunes antes de que entre al contexto del agente. En entornos DeAcero donde Claude Sonnet
(Tier-3) es el modelo primario y el token budget es la principal restricción de costo, RTK
es la optimización de mayor leverage por sesión.

**Reducción típica:**

| Comando | Sin RTK | Con RTK | Reducción |
|---|---|---|---|
| `git status` (100 archivos) | ~4 000 tokens | ~400 tokens | 90% |
| `pytest` (200 tests) | ~12 000 tokens | ~1 200 tokens | 90% |
| `ruff check` (limpio) | ~300 tokens | ~50 tokens | 83% |

**Instalación rápida:**

```bash
cornerstone rtk install --method binary
cornerstone rtk init --scope project
source activate_rtk.sh
```

Ver la guía completa en [rtk.md](rtk.md).

La configuración RTK vive en el bloque `rtk` del marker `.cornerstone`. El starter `base`
incluye un prompt `enable_rtk` durante la generación. En proyectos existentes se puede
activar añadiendo el bloque `rtk` manualmente y corriendo `cornerstone rtk install && cornerstone rtk init`.
