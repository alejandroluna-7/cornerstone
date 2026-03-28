# CornerStone

[![CI](https://github.com/deagentic/cornerstone/actions/workflows/ci.yml/badge.svg)](https://github.com/deagentic/cornerstone/actions/workflows/ci.yml)
[![Docs](https://github.com/deagentic/cornerstone/actions/workflows/docs.yml/badge.svg)](https://github.com/deagentic/cornerstone/actions/workflows/docs.yml)
[![Code style: ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Quality Gate Status](https://snr.kronosb.com/api/project_badges/measure?project=DAGENTIC-CornerStone&metric=alert_status)](https://snr.kronosb.com/dashboard?id=DAGENTIC-CornerStone)

**Cornerstone** es la infraestructura de scaffolding de DeAcero para proyectos Python con Agentic CI/CD. Provee el ecosistema completo de agentes IA — instrucciones, skills, herramientas, observabilidad y mandato ADR-first — preconfigurado y listo para usar desde el día uno.

> **Misión deagentic:** Comprimir el tiempo y costo de modernización de sistemas legacy via Agentic Pipelines — de forma horizontal, entre todos los equipos del grupo.

Cornerstone es el punto de entrada operativo hacia la **Fase F3 "Agents operate"** del roadmap de datos de DeAcero: la fase donde los agentes dejan de ser asistentes y pasan a operar la plataforma de forma autónoma.

---

## Contexto estratégico

DeAcero opera **250+ instancias SQL Server** (versiones 2005-2019), **645 repositorios Bitbucket** en 47 proyectos, **~13 millones de líneas de código** predominantemente en C#/VB.NET, y **65 sistemas legacy** con tickets activos. La Plataforma de Datos y Analítica tiene como meta un **Índice de Madurez Analítica de 4.5 para 2026**.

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

## Qué obtienes

| Componente | Ubicación | Propósito |
|---|---|---|
| Instrucciones de agente | `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules` | Claude Code, Gemini y Cursor preconfigurados |
| Skills de agentes | `.agents/skills/` | 21 skills en 7 dominios — sincronizados automáticamente |
| Herramientas de discovery | `tools/software/discovery/` | SQUIT client, SQL topology, call tree, decompilers y más |
| ADR gate | `tools/check_adr_gate.py` | Bloquea merges en cambios de librería sin ADR |
| CI/CD | `.github/workflows/ci.yml` | ADR gate + tests + emisión de telemetría |
| SDK de telemetría | `.telemetry/` | Observabilidad cross-team — fire-and-forget, opt-in |
| Variables de entorno | `.env` / `.env.example` | Todas las vars centralizadas |
| Setup multiplataforma | `setup/install.sh`, `setup/install.bat` | Linux/Mac y Windows |
| Sync automático | `tools/sync_agents.sh` | Actualiza skills al inicio de cada sesión |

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

## Los 4 Core Pipelines

Todo proyecto generado con Cornerstone está estructurado para ejecutar los 4 pipelines de agentic engineering definidos en `deagentic/knowledge-base`:

| Pipeline | Skill(s) | Propósito |
|---|---|---|
| **Archaeology** | `software-archeologist`, `retro-engineer` | Entender el sistema legacy — generar executions graph, inventario de APIs, BDD specs |
| **Docs** | `adr-writer`, `decision-logger`, `learning-protocol` | Documentar decisiones, extraer reglas de negocio, persistir conocimiento |
| **Architecture** | `architect`, `bdd-writer`, `code-reviewer` | Diseñar la arquitectura target, escribir ADRs, revisar código |
| **Re-implementation** | `tool-writer`, `database-expert`, `gitops-expert` | Implementar la solución moderna con trazabilidad completa |

---

## Skills disponibles (21)

Los skills se sincronizan automáticamente desde `deagentic/cornerstone` al inicio de cada sesión Claude Code.

| Dominio | Skills |
|---|---|
| `core` | learning-protocol, tool-writer |
| `software/architecture` | architect, adr-writer, decision-logger |
| `software/discovery` | software-archeologist, retro-engineer, unknown-domain-protocol |
| `software/quality` | bdd-writer, code-reviewer, technical-writer |
| `infrastructure` | database-expert, gitops-expert |
| `security` | security-expert |
| `design/stitch` | stitch-design, enhance-prompt, design-md, stitch-loop, react-components, shadcn-ui, remotion |
| `hardware` | embedded-specialist, hardware-analyst, smart-card, serial, usb-hid, bluetooth, nfc-rfid |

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

El sync de skills corre automáticamente al abrir el proyecto en Claude Code.
Para forzar manualmente: `bash tools/sync_agents.sh --force`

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
