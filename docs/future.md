# Roadmap y Visión — Cornerstone

> Este documento describe hacia dónde va Cornerstone: la visión estratégica, los componentes planificados, y el horizonte de implementación.
>
> Para el estado actual del sistema ver [general_architecture.md](general_architecture.md).

---

## Visión

Cornerstone evoluciona desde un **template de scaffolding** hacia una **plataforma de infraestructura agentic** que cualquier equipo de DeAcero puede adoptar sin fricción.

El objetivo final es que un desarrollador que abre un proyecto generado con Cornerstone tenga disponible, en contexto y al día, todo el conocimiento acumulado del grupo: reglas de negocio, herramientas, aprendizajes, y sub-agentes especializados — sin configuración manual, sin drift, sin duplicación.

---

## El gap central: distribución de conocimiento

El problema que Cornerstone resuelve hoy de forma parcial:

```
HOY
────
deagentic/cornerstone
└── {{project_slug}}/
    ├── .agents/skills/   ← COPIA estática por proyecto
    └── tools/            ← COPIA estática por proyecto

Consecuencia: cuando un skill se actualiza en el template,
los proyectos existentes no se enteran → drift garantizado.

FUTURO
──────
KDB Central (Knowledge Database)
├── skills/         ← fuente única de verdad, con versioning
├── tools/          ← auto-creadas via service account GitHub
├── reglas negocio  ← extraídas de Confluence + ADRs
└── aprendizajes    ← acumulados por sesión

Acceso: MCP propio → contexto en cualquier proyecto, siempre actualizado
```

---

## Componentes planificados

### 1. CLI `cornerstone` (corto plazo)

El CLI es la capa de orquestación del ecosistema. Hoy existe `cornerstone report`. Los subcomandos planificados:

```bash
cornerstone sync    # sync skills/tools desde deagentic/cornerstone (o KDB)
cornerstone status  # diagnóstico: ADR gate, telemetry, MCPs, última sync
cornerstone deploy  # levanta services/observability/ en el servidor
cornerstone graph   # genera diagrama Mermaid dinámico del proyecto actual
cornerstone report  # reportes del Observability Service (ya existe)
```

**`cornerstone graph`** merece mención especial: en lugar de un diagrama de arquitectura hardcodeado (que se vuelve obsoleto), escanea `.agents/skills/` y `tools/` en tiempo real y genera el Mermaid correspondiente. El diagrama en `general_architecture.md` siempre refleja el estado actual.

```bash
cornerstone graph > docs/general_architecture.md
```

### 2. Servicio de Observabilidad — Deployment (corto plazo)

El código de `services/observability/` está completo. El deployment planificado:

```
Servidor: VPS-IP-REDACTED
Stack:    Docker Compose (ya instalado)
          └── postgres:16-alpine
          └── FastAPI + uvicorn
          └── nginx-proxy (reverse proxy existente)
URL:      http://VPS-IP-REDACTED:8000
          (o dominio si se configura en nginx-proxy)
```

Pasos para activar:
```bash
cd services/observability/
docker compose up -d
# configurar AGENTIC_TELEMETRY_URL como GitHub org secret
# → todos los proyectos empiezan a reportar automáticamente
```

Una sola instancia central recibe eventos de todos los proyectos. Cada proyecto se identifica por su `project_slug` único.

### 3. Sync automático de skills — Madurez (corto plazo)

El `sync_agents.sh` actual sincroniza desde `deagentic/cornerstone` via `gh CLI`. Mejoras planificadas:

- **`cornerstone sync`** como wrapper del script con mejor UX y logging
- **Sincronización bidireccional**: skills locales nuevos pueden proponerse de vuelta al template via PR automático
- **Versionado de skills**: cada skill tendrá versión semántica en su frontmatter YAML para gestionar breaking changes

### 4. Knowledge Database (KDB) — largo plazo

La KDB es el componente que eventualmente reemplaza la distribución por git del template:

```mermaid
graph TB
    subgraph kdb["KDB Central"]
        SEM[Búsqueda semántica\nsobre todo el conocimiento]
        MCP_KDB[MCP propio\ncontexto en cualquier proyecto]
        AUTO[Auto-creación de tools\nvia service account GitHub]
    end

    subgraph sources["Fuentes de conocimiento"]
        ADR_SRC[ADRs de todos los proyectos]
        CONF[Confluence — 117 espacios]
        SKILLS_SRC[Skills acumulados]
        LEARN[Aprendizajes de sesión\nlearning-protocol]
    end

    subgraph consumers["Consumidores"]
        PROJ1[Proyecto ARE]
        PROJ2[Proyecto X]
        PROJN[Proyecto N...]
    end

    sources --> kdb
    MCP_KDB --> consumers
```

**Componentes de la KDB:**

| Componente | Descripción |
|---|---|
| Búsqueda semántica | Embeddings sobre skills, ADRs, docs de conocimiento |
| MCP propio | Expone `search_knowledge`, `get_skill`, `get_tool`, `get_rule` |
| Service account GitHub | Crea/actualiza tools en repos automáticamente |
| Sync a petición | Pull de cualquier proyecto hacia la KDB |

**Evolución del sync:**

```
HOY                              FUTURO
───────────────────────          ───────────────────────
sync_agents.sh                   sync_agents.sh
  gh repo clone cornerstone   →    cornerstone sync --from-kdb
  rsync .agents/skills/            MCP query → skills actualizados
  (git pull)                       (mismo contrato, diferente backend)
```

La interfaz del script no cambia — solo el backend. Los proyectos existentes no requieren modificación.

### 5. MCPs adicionales (mediano plazo)

DeAcero tiene varios MCPs en estado "pendiente de configuración":

| MCP | Estado | Impacto para Cornerstone |
|---|---|---|
| BigQuery | Pendiente config | Acceso a datos de producción desde agentes |
| dbt | Pendiente config | Lineaje de transformaciones de datos |
| SQL Server | Pendiente config | Análisis directo de bases legacy (complementa SQUIT) |
| Airflow / Cloud Composer 2 | Pendiente config | Orquestación de pipelines desde agentes |
| Dataplex | Pendiente config | Governance y calidad de datos |
| gcloud | Pendiente config | Operaciones GCP desde agentes |

Cada MCP activo se refleja en el `.env` del proyecto generado y en `cornerstone status`.

### 6. ADR Gate — Rollout (mediano plazo)

El ADR gate existe y funciona. El plan de adopción:

| Fase | Alcance | Criterio |
|---|---|---|
| Evaluación | Proyecto ARE | En curso — validando que el gate no bloquea innecesariamente |
| Adopción inicial | Nuevos proyectos generados con Cornerstone | Post-validación ARE |
| Rollout | Todos los proyectos DeAcero que adopten Cornerstone | Cuando el template sea estándar de facto |

---

## Roadmap por horizonte

```mermaid
gantt
    title Cornerstone Roadmap 2026
    dateFormat  YYYY-MM
    section Corto plazo
    Observability deploy (VPS-IP-REDACTED)   :2026-03, 1M
    CLI cornerstone (sync, status, deploy) :2026-03, 2M
    cornerstone graph (Mermaid dinámico)   :2026-04, 1M
    ADR gate validación ARE                :2026-03, 2M
    section Mediano plazo
    MCPs adicionales (BigQuery, dbt, SQL)  :2026-05, 3M
    Sync bidireccional skills              :2026-05, 2M
    ADR gate rollout nuevos proyectos      :2026-06, 2M
    section Largo plazo
    KDB — diseño e infraestructura         :2026-07, 3M
    KDB — MCP y búsqueda semántica         :2026-09, 3M
    Migrar sync de git pull a KDB MCP      :2026-11, 2M
```

---

## Principios de diseño que guían el roadmap

1. **Opt-in, zero-impact**: ningún componente nuevo rompe proyectos existentes. La ausencia de una variable de entorno siempre es un no-op silencioso.

2. **Mismo contrato, evolución de backend**: `sync_agents.sh` hoy usa `gh clone`; mañana usará el MCP de la KDB. La interfaz no cambia.

3. **Un proyecto, un `project_slug`**: el Observability Service es una instancia central. La identidad del proyecto es el slug — no hay multi-tenancy adicional.

4. **General antes que específico**: cualquier skill o tool creado para un proyecto debe poder generalizarse y subirse a `deagentic/cornerstone`. Lo específico del dominio vive en el proyecto; lo reutilizable vive en el template.

5. **Mermaid dinámico**: ningún diagrama de arquitectura es estático. `cornerstone graph` genera el diagrama desde el estado real del proyecto.
