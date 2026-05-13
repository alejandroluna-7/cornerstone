# Roadmap y Visión — Cornerstone

> Este documento describe la evolución de Cornerstone dentro del plan de modernización de DeAcero.
> Para el estado actual ver [general_architecture.md](general_architecture.md).

---

## El contexto: F3 "Agents operate"

El roadmap de la Plataforma de Datos y Analítica de DeAcero está estructurado en 4 fases. Cornerstone es la infraestructura que habilita la fase final:

```mermaid
gantt
    title Roadmap Plataforma D&A — DeAcero 2026
    dateFormat YYYY-MM
    section Plataforma de Datos
    F0 "Stop the bleeding"    :done, 2026-01, 3M
    F1 "Replace the engines"  :active, 2026-03, 3M
    F2 "Make it fast"         :2026-07, 3M
    F3 "Agents operate"       :2026-10, 3M
    section Cornerstone
    ARE + primeros agentes    :done, 2026-01, 3M
    MCP Replication Monitor   :active, 2026-03, 3M
    Agentes governance+calidad :2026-07, 3M
    11 MCP agents producción  :crit, 2026-10, 3M
```

**F3 "Agents operate"** (Oct-Dic 2026) — el objetivo declarado: **11 agentes MCP en producción**, menos de 40 horas/mes de firefighting, 50+ usuarios en autoservicio. Cornerstone es la plataforma desde la que se construyen y operan esos agentes.

---

## Los 11 agentes MCP target (F3)

| Célula | Agente | Propósito | Fase |
|---|---|---|---|
| **Data Engineering** | Replication Monitor | Monitoreo y auto-healing de streams | F1 |
| **Data Engineering** | dbt Operator | Trigger, consulta, backfill de dbt | F2 |
| **Data Engineering** | Pipeline Doctor | Diagnóstico automatizado de fallos | F3 |
| **Data Engineering** | Cost Optimizer | Análisis semanal de costos BigQuery | F3 |
| **Data Governance** | Metadata Sync | Sincronización dbt → Dataplex | F2 |
| **Data Governance** | Schema Guardian | Proteger de schema changes no autorizados | F2 |
| **Data Governance** | Quality Auditor | Quality checks proactivos | F2 |
| **Data Governance** | Lineage Tracker | Linaje end-to-end actualizado | F2 |
| **Reporting** | Dashboard Generator | Crear/clonar dashboards Looker | F3 |
| **Reporting** | Metric Catalog | Consultar métricas y definiciones | F3 |
| **Reporting** | Export Agent | Exportación self-service con quality checks | F3 |

Cada uno de estos agentes será un proyecto scaffoldeado con Cornerstone, con sus propios ADRs, skills especializados, y telemetría conectada al Observability Service central.

---

## El gap central: distribución de conocimiento

El problema que Cornerstone resuelve hoy de forma parcial:

```
HOY — distribución estática
────────────────────────────────────────────────────────
deagentic/cornerstone
└── {{project_slug}}/
    ├── .agents/skills/   ← COPIA en cada proyecto generado
    └── tools/            ← COPIA en cada proyecto generado

Problema: cuando un skill se actualiza en el template,
los proyectos existentes no se enteran → drift garantizado.

SOLUCIÓN ACTUAL — sync automático
────────────────────────────────────────────────────────
tools/sync_agents.sh (UserPromptSubmit hook, 24h throttle)
→ gh repo clone deagentic/cornerstone --depth=1
→ rsync .agents/skills/
→ misma interfaz, actualización automática

FUTURO — KDB Central
────────────────────────────────────────────────────────
Knowledge Database
├── skills con versioning semántico
├── tools auto-creadas via service account GitHub
├── reglas de negocio extraídas de Confluence + ADRs
└── aprendizajes acumulados por sesión

sync_agents.sh → cornerstone sync --from-kdb (mismo contrato, backend KDB)
```

---

## Componentes planificados

### 1. CLI `cornerstone` completo (modo dual)

El CLI es la capa de orquestación del ecosistema. Hoy ya existen comandos funcionales de Factory (`new`, `starters`) y Runtime (`status`, `emit`, `adr`, `commit`, `eval`, `mcp`, `report`). Los subcomandos adicionales planificados:

```bash
cornerstone sync     # sync skills/tools desde deagentic/cornerstone (o KDB)
cornerstone deploy   # levanta services/observability/ en <VPS_IP>
cornerstone graph    # genera diagrama Mermaid dinámico del proyecto actual
```

**`cornerstone graph`** — en lugar de diagramas de arquitectura hardcodeados (que se vuelven obsoletos), escanea `.agents/skills/` y `tools/` en tiempo real y genera el Mermaid:

```bash
cornerstone graph > docs/general_architecture.md
# El diagrama siempre refleja el estado real del proyecto
```

### 2. Observability Service — Deployment (corto plazo)

`services/observability/` está completo. El deployment planificado usa el servidor existente:

```
Servidor:  <VPS_IP>
Stack:     Docker Compose (ya instalado, nginx-proxy activo)
Servicios: postgres:16-alpine + FastAPI + uvicorn
URL:       http://<VPS_IP>:8000

Activación org-wide:
  Configurar AGENTIC_TELEMETRY_URL como GitHub org secret
  → todos los proyectos empiezan a reportar automáticamente
  → sin cambios de código en los proyectos existentes
```

**Una instancia central, identificación por `project_slug`.**

El Observability Service responde directamente a la necesidad de Track C (SRE) del roadmap de plataforma: dashboards E2E, alertas, y métricas de health de los agentes IA — complementando Datadog para la capa de agentes.

### 3. Métricas de adopción — alineación con KPIs de plataforma

El Observability Service provee métricas directamente alineadas con los KPIs de la Plataforma D&A:

| KPI de Plataforma | Evento Cornerstone | Métrica |
|---|---|---|
| ROI de plataforma | `skill.invoked` | Costo USD por equipo/modelo/skill |
| Índice de Madurez (4.5 meta) | `knowledge.created` | ADRs + skills creados por proyecto |
| Adopción de agentes | `project.generated` | Proyectos nuevos por período |
| Quality gates | `ci.run` | ADR gate pass rate por proyecto |
| Reducción firefighting | `ci.run` | CI pass rate trend |

### 4. ADR Gate — Rollout al resto de equipos

El mandato ADR-first está en evaluación en el proyecto ARE. Plan de adopción:

| Fase | Alcance | Criterio de entrada |
|---|---|---|
| Evaluación | Proyecto ARE | En curso — validando workflow sin bloqueos innecesarios |
| Adopción inicial | Nuevos proyectos con Cornerstone | Post-validación ARE |
| Rollout | Todos los proyectos deagentic | Cuando Cornerstone sea estándar de facto |

El ADR gate es el mecanismo técnico que implementa el **Manifiesto de Desarrollo de DeAcero** (regla 11: "cada solución requiere diagrama de componentes") y los lineamientos técnicos (SMOD): código con trazabilidad completa de decisiones.

### 5. MCPs pendientes de configuración

El wiki de DeAcero lista 6 MCPs por configurar que, una vez activos, estarán disponibles en todos los proyectos Cornerstone:

| MCP | Impacto para Cornerstone |
|---|---|
| **BigQuery** | Acceso a DWH de producción desde agentes — habilita dbt Operator y Cost Optimizer |
| **dbt** | Linaje de transformaciones — habilita Schema Guardian y Quality Auditor |
| **SQL Server** | Análisis directo de bases legacy — complementa SQUIT para los 250+ servidores |
| **Airflow / Cloud Composer 2** | Orquestación de pipelines desde agentes — habilita dbt Operator |
| **Dataplex** | Catálogo universal — habilita Metadata Sync y Lineage Tracker |
| **gcloud** | Operaciones GCP — habilita deploy, monitoring, y gestión de recursos |

Cada MCP activo se refleja en el `.env` del proyecto y en `cornerstone status`.

### 6. Knowledge Database — KDB (largo plazo)

La KDB es el componente que eventualmente reemplaza la distribución estática del template:

```mermaid
graph TB
    subgraph kdb["KDB Central"]
        SEM["Búsqueda semántica\nsobre todo el conocimiento acumulado"]
        MCP_KDB["MCP propio\ncontexto en cualquier proyecto"]
        AUTO["Auto-creación de tools\nvia service account GitHub"]
    end

    subgraph sources["Fuentes de conocimiento"]
        ADR_SRC["ADRs de todos los proyectos"]
        CONF["Confluence — 117 espacios\nPDYA2 · MDE · ARQ · DYG..."]
        SK["Skills del ecosistema"]
        LEARN["Aprendizajes de sesión\nlearning-protocol"]
    end

    subgraph consumers["Proyectos Cornerstone"]
        ARE["Proyecto ARE"]
        MCP_AGT["11 agentes MCP"]
        OTROS["Proyectos futuros"]
    end

    sources --> kdb
    MCP_KDB --> consumers
```

La KDB unifica el conocimiento distribuido en 117 espacios de Confluence, cientos de repos de Bitbucket, y los ADRs de todos los proyectos — haciéndolo consultable semánticamente desde cualquier sesión de agente.

**Evolución del sync — mismo contrato, diferente backend:**

```
HOY                                    FUTURO
─────────────────────────────          ─────────────────────────────
cornerstone sync                       cornerstone sync
  gh repo clone cornerstone    →         MCP query → KDB
  rsync .agents/skills/                  skills + reglas de negocio
                                         + aprendizajes acumulados
```

---

## Alineación con el Plan de Modernización de DeAcero

Cornerstone es el vehículo técnico que conecta la **misión deagentic** ("comprimir tiempo y costo de modernización via Agentic Pipelines") con el **plan estratégico de la Plataforma D&A** (alto Índice de Madurez, pipeline de proyectos de alto valor):

```mermaid
graph LR
    subgraph vision["Visión estratégica DeAcero"]
        COE["CoE D&A\nMaturity 4.5 — 2026"]
        ROI["Alto retorno de inversión\nen pipeline"]
        F3["F3: Agents operate\n11 MCP agents"]
    end

    subgraph cornerstone["Cornerstone habilita"]
        ARCH["Archaeology Pipeline\nEntender sistemas legacy\nmillones de líneas de código"]
        INFRA["Infraestructura agentic\nADR-first · Skills · Telemetría"]
        OPS["Operación autónoma\n11 agentes MCP scaffoldeados"]
    end

    ARCH --> COE
    INFRA --> F3
    OPS --> ROI
```

**Los principios que guían esta evolución:**

1. **Opt-in, zero-impact** — ningún componente nuevo rompe proyectos existentes. La ausencia de `AGENTIC_TELEMETRY_URL` siempre es un no-op silencioso.
2. **Mismo contrato, evolución de backend** — `sync_agents.sh` hoy usa `gh clone`; mañana el MCP de la KDB. La interfaz del script no cambia.
3. **Un proyecto, un `project_slug`** — el Observability Service es una instancia central. La identidad del proyecto es el slug.
4. **General antes que específico** — cualquier skill o tool creado para un proyecto debe generalizarse y subirse a `deagentic/cornerstone`. Lo específico del dominio vive en el proyecto; lo reutilizable en el template.
5. **Mermaid dinámico** — ningún diagrama de arquitectura es estático. `cornerstone graph` genera el diagrama desde el estado real del proyecto.

---

## Research Track: ICLR 2027 Experiment Pipeline

> Cornerstone contiene los ingredientes para una publicación académica en ICLR 2027.
> Esta sección define los 7 experimentos que conectan hallazgos de ICLR 2025 con la infraestructura existente.
> Referencia completa: `papers/experiment-design-protocol.docx`
> Meta-análisis de papers fuente: `papers/meta-analisis-iclr2025.docx`

### Papers fuente (ICLR 2025)

| Paper | Concepto clave | Aplicación a Cornerstone |
|---|---|---|
| **ADAS** (Hu et al., UBC/Vector) | Meta Agent Search — programar agentes en código Turing-completo | Meta-agente que genera skills nuevos sobre cornerstone-agents |
| **AFlow** (Zhang et al., Fudan) | MCTS sobre workflows representados como código + Operators | MCTS Skill Selection sobre el catálogo de 39+ skills |
| **SWE-Search** (Antoniades et al., UCSB/Mila) | Value Agent con feedback cualitativo NL + numérico | Value Agent para evaluar estado de modernización de repos |
| **WorfBench** (Qiao et al.) | Benchmark DAG de workflow generation | Benchmark industrial derivado de repos DeAcero |

### Experimentos

```mermaid
gantt
    title Research Track — ICLR 2027 Submission
    dateFormat YYYY-MM-DD
    axisFormat %b %d
    section P0 — Crítico
    EXP-01 Baseline metricas              :exp01, 2026-04-01, 14d
    EXP-06 JIT Instantiation formal       :exp06, after exp01, 21d
    EXP-02 MCTS Skill Selection           :exp02, 2026-05-01, 42d
    section P1 — Alto
    EXP-03 Value Agent modernizacion      :exp03, 2026-05-15, 28d
    EXP-05 DAG Benchmark industrial       :exp05, 2026-06-15, 28d
    EXP-04 Meta Agent Search de skills    :exp04, 2026-06-15, 42d
    section P2 — Longitudinal
    EXP-07 Knowledge Loop medible         :exp07, 2026-07-15, 28d
    section Paper
    Writing + arXiv                       :paper, 2026-08-15, 35d
    ICLR 2027 submission deadline         :milestone, 2026-09-20, 0d
```

#### EXP-01 — Baseline de Costo, Throughput y Calidad por Skill `P0`

- **Hipótesis:** Sin baseline cuantitativo, cualquier mejora es anecdótica.
- **Método:** Instrumentar 5+ repos activos durante 2 semanas; extraer métricas con `cornerstone report`.
- **Métricas:** Costo USD/skill, throughput (CI runs/día), quality gate pass rate, tokens/skill, time-to-completion.
- **Dependencias:** Observability service operativo, telemetry SDK conectado.
- **Output:** JSON schema de métricas base; dashboard reproducible.

#### EXP-02 — MCTS Skill Selection vs. Routing Determinista `P0`

- **Hipótesis:** Un selector MCTS que explora combinaciones de skills descubrirá combinaciones no contempladas por el routing manual, mejorando CI pass rate ≥ 5%.
- **Paper fuente:** AFlow — soft mixed probability selection: `P_mixed(i) = λ·(1/n) + (1-λ)·softmax(α·(s_i - s_max))`.
- **Método:** Implementar selección MCTS sobre las ~200 combinaciones viables de skills. Cada nodo MCTS = combinación de skills. Evaluación = CI pass rate + costo (Pareto). 20 iteraciones. Comparar contra routing determinista actual (AGENTS.md).
- **Dependencias:** EXP-01 completado, `cornerstone sync` operativo, ≥ 10 skills disponibles.
- **Success criteria:** ≥ 5% mejora en CI pass rate; ≥ 2 combinaciones de skills nuevas descubiertas.

#### EXP-03 — Value Agent para Evaluación de Modernización `P1`

- **Hipótesis:** Un Value Agent que genera score + explicación NL produce priorizaciones más útiles que métricas cuantitativas solas.
- **Paper fuente:** SWE-Search — hybrid value function (numérico + qualitative NL).
- **Método:** VA evalúa 10 repos usando output de discovery tools + telemetry. 3 ingenieros rankean independientemente. Medir correlación Spearman (target: ρ ≥ 0.7). Ablation: score+NL vs. score-only vs. NL-only.
- **Dependencias:** EXP-01 completado, discovery tools ejecutados en ≥ 5 repos.

#### EXP-04 — Meta Agent Search para Generación de Skills `P1`

- **Hipótesis:** Un meta-agente que analiza el archivo de skills y programa skills nuevos puede descubrir patterns no contemplados por humanos.
- **Paper fuente:** ADAS — Meta Agent Search con archivo creciente + stepping stones.
- **Método:** 25 iteraciones. Meta-agente (Claude Opus) genera nuevo skill como `SKILL.md` + `evals.json`. Auto-reflexión para novedad. Evaluación en 3 repos de validación. Documentar stepping stones (como ADAS Fig 2a).
- **Dependencias:** EXP-01 y EXP-02 completados, ≥ 20 skills con evals.json.
- **Presupuesto estimado:** ~200 USD en tokens.

#### EXP-05 — DAG Workflow Benchmark sobre Repos Industriales `P1`

- **Hipótesis:** Un benchmark derivado de repos industriales reales mostrará gaps chain-vs-graph mayores que WorfBench (> 15%).
- **Paper fuente:** WorfBench — workflow generation como DAGs; f1_chain vs. f1_graph.
- **Método:** Anotar manualmente 50 gold-standard workflows sobre 10 repos. Evaluar GPT-4, Claude-3.5, Llama-3.1-70B con two-shot prompting. Calcular f1_chain y f1_graph con WorfEval. Análisis de errores (Granularity, Explicitness, Graph, Format).
- **Dependencias:** Discovery tools ejecutados en ≥ 10 repos, grafos de dependencias generados.
- **Nota IP:** Anonimizar nombres de tablas/procedures; publicar solo estructura DAG.

#### EXP-06 — JIT Instantiation: Medición Formal del Overhead `P0`

- **Hipótesis:** JIT instantiation reduce consumo de tokens de contexto ≥ 40% vs. cargar todas las skills, sin degradar CI pass rate (< 2% diferencia).
- **Paper fuente:** Contribución original de Cornerstone — ningún paper de ICLR estudia esto.
- **Método:** 5 repos × 10 tasks cada uno en dos modos: (A) JIT routing actual, (B) ALL skills cargados. Medir tokens, CI pass rate, latencia, costo USD. Analizar: distribución de skills cargados vs. usados en modo ALL.
- **Dependencias:** EXP-01 completado, ≥ 2 configuraciones de capabilities distintas.
- **Esta es la contribución más original para ICLR.**

#### EXP-07 — Knowledge Loop como Lifelong Learning Medible `P2`

- **Hipótesis:** Skills que se benefician del knowledge loop mejoran su performance medida en evals a lo largo del tiempo.
- **Paper fuente:** ADAS (archivo creciente) + Cornerstone (learning-protocol).
- **Método:** Experimento longitudinal. Al final del periodo, regresión eval_score vs. num_learnings por skill. Medir PRs generados por learning-protocol, merge rate, time-to-improvement.
- **Dependencias:** Todos los experimentos anteriores completados; ≥ 20 entries en learning_log.md.

### Mapeo a secciones del paper

| Sección del paper ICLR 2027 | Experimentos fuente |
|---|---|
| Problem Formulation — JIT skill instantiation | EXP-06 |
| Method — MCTS Skill Selection | EXP-02 |
| Method — Value Agent | EXP-03 |
| Experiments — Baseline | EXP-01 |
| Experiments — JIT vs. All | EXP-06 |
| Experiments — MCTS results | EXP-02 |
| Experiments — Industrial Benchmark | EXP-05 |
| Experiments — Meta Agent skills | EXP-04 |
| Lifelong Learning analysis | EXP-07 |

### Recursos estimados

> Modelo detallado: `papers/eval-resource-estimation.xlsx` (5 hojas con sensibilidad y cash flow)

#### Costo API por corrida de eval

| Experimento | Modelo primario | Llamadas API × Runs | Tokens input (M) | Tokens output (M) | Costo USD |
|---|---|---|---|---|---|
| **EXP-01** Baseline | claude-sonnet-4-6 | 15 × 3 = 45 | 0.360 | 0.090 | **$2.43** |
| **EXP-02** MCTS Selection | claude-sonnet-4-6 + haiku | 625 × 5 = 3,125 | ~32.0 | ~4.0 | **$23.12** ¹ |
| **EXP-03** Value Agent | claude-opus-4-6 | 90 × 3 = 270 | 4.500 | 0.720 | **$74.70** ¹ |
| **EXP-04** Meta Agent Search | claude-opus-4-6 | 375 × 3 = 1,125 | 6.000 | 0.900 | **$242.55** ¹ |
| **EXP-05** DAG Benchmark | sonnet + gpt-4o + gpt-4o-mini | 150 × 1 = 150 | 2.400 | 0.600 | **$9.64** ¹ |
| **EXP-06** JIT Instantiation | claude-sonnet-4-6 | 500 × 5 = 2,500 | 12.000 | 1.500 | **$91.50** ¹ |
| **EXP-07** Knowledge Loop | claude-sonnet-4-6 | 60 × 1 = 60 | 0.720 | 0.180 | **$4.86** |
| | | | | **TOTAL API** | **~$449** |

¹ Costo multi-modelo (incluye orchestrator, evaluator, reflector roles). Ver xlsx para desglose.

#### Esfuerzo humano

| Experimento | Setup | Coding | Anotación | Análisis | Total (person-days) |
|---|---|---|---|---|---|
| EXP-01 | 2 | 3 | 0 | 2 | **7** |
| EXP-02 | 3 | 8 | 0 | 3 | **14** |
| EXP-03 | 2 | 5 | 3 | 3 | **13** |
| EXP-04 | 3 | 10 | 0 | 4 | **17** |
| EXP-05 | 2 | 5 | 10 | 5 | **22** |
| EXP-06 | 2 | 5 | 0 | 3 | **10** |
| EXP-07 | 1 | 3 | 0 | 5 | **9** |
| **TOTAL** | **15** | **39** | **13** | **25** | **92 (~18.4 pw)** |

#### Resumen ejecutivo de costos (escenario base)

| Recurso | Estimación | Notas |
|---|---|---|
| Tokens API (Claude + GPT-4) | ~$449 USD (base), ~$809 (pesimista) | EXP-04 es el más costoso (~$243 USD) |
| Tiempo de ingeniería | ~18.4 person-weeks (92 person-days) | 2-3 ingenieros × 4 meses |
| Anotación manual (EXP-05) | ~2 person-weeks (10 person-days) | 50 gold standard workflows |
| CI compute | ~112 horas (~$56 USD) | GitHub Actions |
| Co-autor académico | 1 persona | Recomendado para framing teórico |

### Conferencias alternativas (paralelas a ICLR 2027)

| Conferencia | Deadline estimado | Contenido |
|---|---|---|
| **ICSE 2027** | Sep-Oct 2026 | EXP-05 benchmark + EXP-06 JIT (software engineering angle) |
| **FSE / ASE 2027** | ~Mar 2027 | Paper de sistema completo sobre Cornerstone |
| **MLSys 2027** | ~Oct 2026 | EXP-06 + EXP-01 (systems + cost perspective) |
| **NeurIPS Datasets Track** | ~May 2027 | EXP-05 como dataset contribution |
