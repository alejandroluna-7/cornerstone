# CornerStone

[![CI](https://github.com/deagentic/cornerstone/actions/workflows/ci.yml/badge.svg)](https://github.com/deagentic/cornerstone/actions/workflows/ci.yml)
[![Docs](https://github.com/deagentic/cornerstone/actions/workflows/docs.yml/badge.svg)](https://github.com/deagentic/cornerstone/actions/workflows/docs.yml)
[![Code style: ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Quality Gate Status](https://snr.kronosb.com/api/project_badges/measure?project=DAGENTIC-CornerStone&metric=alert_status)](https://snr.kronosb.com/dashboard?id=DAGENTIC-CornerStone)

**Cornerstone** is an Open Governance & Modernization Framework for Agentic Software Engineering. It provides a complete ecosystem for AI agents—instructions, skills, tools, observability, and an ADR-first mandate—preconfigured to accelerate the modernization of complex source systems.

> **Modernization Mission:** Compress the time and cost of modernizing legacy infrastructure via Agentic Pipelines—decoupling business logic from technical debt through autonomous agent coordination.

Cornerstone is the operational entry point for the **"Agents Operate"** phase of digital transformation: where agents move from being assistants to autonomously managing and evolving the platform.

---

## Strategic Context

Originally developed for the **DeAcero Modernization Roadmap**, Cornerstone has successfully governed the modernization of hundreds of database instances, millions of lines of C#/.NET code, and dozens of legacy business systems. Today, it is an open-source framework for any organization looking to scale their agentic engineering capabilities with high governance and traceability.

El camino de modernización está estructurado en **4 fases** (F0-F3). Cornerstone habilita la fase primera, y ultima

| Fase | Periodo | Lema | Rol de Cornerstone |
|------|---------|------|--------------------|
| F0 Foundation | Ene-Mar 2026 | "Stop the bleeding" | Scaffolding del proyecto ARE y primeros agentes |
| F1 Ingesta Managed | Mar-Jun 2026 | "Replace the engines" | MCP Replication Monitor PoC |
| F2 Transformación | Jul-Sep 2026 | "Make it fast" | Agentes de governance y calidad |
| **F3 Autonomía** | **Oct-Dic 2026** | **"Agents operate"** | **11 agentes MCP en producción** |

---

## Quickstart

```bash
# Prerequisitos
pip install git+https://github.com/deagentic/cornerstone
gh auth login          # requerido para sync automático de skills

# Generar proyecto
cornerstone new
```

---

## What's Included

| Component | Location | Purpose |
|---|---|---|
| Agent Instructions | `AGENTS.md` (router), `CLAUDE.md`, `GEMINI.md` | Hierarchical context-based routing (ADR-0029) |
| Agent Skills | `.agents/skills/` | Composed capabilities via sparse-checkout of `deagentic/cornerstone-agents` |
| Discovery Tools | `tools/software/discovery/` | SQUIT client, SQL topology, call tree, decompilers, and more |
| ADR Gate | `tools/check_adr_gate.py` | Enforces documentation-first development for core logic changes |
| CI/CD Infrastructure | `.github/workflows/ci.yml` | Integrated ADR gate + testing + telemetry emission |
| Telemetry SDK | `.telemetry/` | Cross-team observability — fire-and-forget, opt-in |
| Environment Config | `.env` / `.env.example` | Centralized project and secret management |
| Multi-platform Setup | `setup/install.sh`, `setup/install.bat` | Native installation for Linux/Mac and Windows |
| Auto-Sync | `cornerstone sync` | Synchronizes only the specific skills required for the project |
| Quality Skills (TDD+BDD) | `.agents/skills/software/quality/` | `tech-lead`, `tdd-developer`, `qa-validator`: the core engineering team (ADR-0039) |

---

## Variables del template

| Variable | Default | Descripción |
|---|---|---|
| `project_name` | My Project | Nombre legible del proyecto |
| `project_slug` | my-project | Nombre del repo (kebab-case) |
| `package_name` | my_package | Nombre del paquete Python (snake_case) |
| `github_username` | myuser | Usuario u org de GitHub |
| `description` | ... | Descripción de una línea |
| `author` | Your Name | Nombre del autor |
| `python_version` | 3.11 | Versión mínima de Python para CI |
| `library_path` | library | Subdirectorio del paquete Python |
| `adr_path` | docs/adr | Subdirectorio para ADRs |
| `squit_api_key` | — | API key de SQUIT (5.7M objetos SQL legacy de DeAcero) |
| `agentic_telemetry_url` | — | URL del Observability Service central |

---

## Los 7 Starters

| Starter | Propósito |
|---------|-----------|
| `base` | Discovery y modernización de propósito general (ADR-first, skills, telemetría) |
| `cli` | Aplicación dual-mode (CLI + MCP), arquitectura hexagonal (ADR-0025) |
| `mcp` | Servidor MCP puro, puertos y adaptadores, sin CLI |
| `api` | Microservicio FastAPI + PostgreSQL con migraciones Alembic |
| `pipeline` | Pipeline de datos Kedro con exposición MCP — nodos funciones puras (ADR-0040) |
| `archaeology` | Arqueología de sistemas legacy: reverse-engineer → BDD specs → handoff al equipo TDD |
| `agents` | Repositorio de skills gobernado — `SKILL.md` + `soul.md` + evals + ADR gate (ADR-0054) |

---

## Los 5 Core Pipelines

Todo proyecto generado con Cornerstone está estructurado para ejecutar los 5 pipelines de agentic engineering definidos en `deagentic/knowledge-base`:

| Pipeline | Skill(s) | Propósito |
|---|---|---|
| **Archaeology** | `software-archeologist`, `retro-engineer` | Entender el sistema legacy — generar executions graph, inventario de APIs, BDD specs |
| **Docs** | `adr-writer`, `decision-logger`, `learning-protocol` | Documentar decisiones, extraer reglas de negocio, persistir conocimiento |
| **Architecture** | `architect`, `bdd-writer`, `code-reviewer` | Diseñar la arquitectura target, escribir ADRs, revisar código |
| **Re-implementation** | `tool-writer`, `database-expert`, `gitops-expert` | Implementar la solución moderna con trazabilidad completa |
| **TDD+BDD** | `tech-lead`, `tdd-developer`, `qa-validator`, `bdd-writer`, `code-reviewer` | Story intake → BDD scenarios → Red→Green→Refactor → QA validation |

---

## Skills disponibles (42)

Los skills se sincronizan bajo demanda desde `deagentic/cornerstone-agents` mediante el comando `cornerstone sync`.

| Capacidad | Descripción |
|---|---|
| `common` | Skills universales (ADR, Architect, BDD, etc.) siempre incluidos |
| `cli` | Manejo de versiones y estándares POSIX |
| `archaeology` | SQUIT, COBOL, retro-engineering de legacy |
| `server` | APIs, Hexagonal architecture, FastMCP |
| `frontend` | Stitch design loop, shadcn-ui, React |
| `hardware` | Serial, Bluetooth, NFC, USB-HID |
| `pipeline` | Kedro builder, dbt, data-lineage |
| `quality` | tech-lead (story gate), tdd-developer (TDD cycle), qa-validator (pre-merge) |

---

## Después de generar

```bash
cd <project_slug>

# 1. Configurar variables de entorno
cp .env.example .env
# editar .env: SQUIT_API_KEY y AGENTIC_TELEMETRY_URL

# 2. Instalar dependencias
pip install -e ".[dev]"    # Instalar herramientas base, testing y linting
bash setup/install.sh      # Instalar pre-commit hooks (Linux/Mac)
# setup\install.bat        # Instalar pre-commit hooks (Windows)

# 3. Abrir el índice de ADRs — escribir ADR-0001 antes de cualquier código
open docs/adr/index.md
```

El sync de skills corre automáticamente en el primer `new` y puede forzarse con `cornerstone sync`.
Para override de capacidades: `cornerstone sync --capabilities archaeology,server`

---

## El mandato ADR-first

Cualquier cambio en `<library_path>/<package_name>/` requiere un nuevo ADR en `docs/adr/`.
El CI gate (`tools/check_adr_gate.py`) lo enforcea en cada PR.
Bypass para fixes triviales: `[skip-adr]` en el commit message.

---

## Prerequisitos

- Python 3.11+
- `pip install git+https://github.com/deagentic/cornerstone`
- [GitHub CLI](https://cli.github.com/) instalado y autenticado (`gh auth login`)
- Docker (opcional — para Observability Service)

---

## Documentación

- [Arquitectura General](docs/general_architecture.md)
- [Roadmap y Visión](docs/future.md)
- [ADRs del template](docs/adr/index.md)
- [knowledge-base deagentic](https://github.com/deagentic/knowledge-base)
