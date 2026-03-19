# Cornerstone

**Cornerstone** es el template [cookiecutter](https://cookiecutter.readthedocs.io/) de DeAcero para scaffoldear proyectos Python con infraestructura completa de Agentic CI/CD, mandato ADR-first, y el ecosistema de agentes IA de DeAcero preconfigurado.

> **Misión:** Comprimir el tiempo y costo de modernización de sistemas legacy via Agentic Pipelines — de forma horizontal, entre todos los equipos de desarrollo del grupo.

---

## Quickstart

```bash
# Prerequisitos
pip install cookiecutter
gh auth login          # requerido para sync de skills

# Generar proyecto
cookiecutter gh:deagentic/cornerstone
```

O desde una copia local:

```bash
cookiecutter path/to/cornerstone
```

---

## Qué obtienes

| Componente | Ubicación | Propósito |
|---|---|---|
| Instrucciones de agente | `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules` | Punto de entrada para Claude, Gemini y Cursor |
| Skills de agentes | `.agents/skills/` | 21 skills en 7 dominios — se sincronizan automáticamente |
| Herramientas de discovery | `tools/software/discovery/` | SQUIT client, SQL topology, call tree, y más |
| ADR gate | `tools/check_adr_gate.py` | Bloquea merges sin ADR en cambios de librería |
| CI/CD | `.github/workflows/ci.yml` | ADR gate + tests + emisión de telemetría |
| SDK de telemetría | `.telemetry/` | Observabilidad de agentes — fire-and-forget, opt-in via env var |
| Variables de entorno | `.env` / `.env.example` | Todas las vars del proyecto en un solo lugar |
| Setup multiplataforma | `setup/install.sh`, `setup/install.bat` | Instalación de dependencias en Linux/Mac y Windows |
| Sync automático | `tools/sync_agents.sh` | Actualiza skills al inicio de cada sesión Claude Code |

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
| `squit_api_key` | — | API key de SQUIT (búsqueda semántica SQL) |
| `agentic_telemetry_url` | — | URL del servicio de observabilidad central |

---

## Después de generar

```bash
cd <project_slug>

# 1. Configurar variables de entorno
cp .env.example .env       # ya pre-llenado con los valores del cookiecutter
# editar .env si es necesario

# 2. Instalar dependencias
bash setup/install.sh      # Linux/Mac
# setup\install.bat        # Windows

# 3. Abrir el índice de ADRs — escribir ADR-0001 antes de cualquier código
open docs/adr/index.md
```

El sync de skills corre automáticamente la próxima vez que abras el proyecto en Claude Code.
Para forzarlo manualmente: `bash tools/sync_agents.sh --force`

---

## El mandato ADR-first

Cualquier cambio en `<library_path>/<package_name>/*.py` requiere un nuevo ADR en `docs/adr/`.
El CI gate (`tools/check_adr_gate.py`) lo enforcea automáticamente en cada PR.

**Bypass para fixes triviales:** agrega `[skip-adr]` al mensaje de commit.

---

## Skills disponibles

Los skills son instrucciones especializadas para agentes IA. Se sincronizan desde `deagentic/cornerstone` al inicio de cada sesión.

| Dominio | Skills |
|---|---|
| `core` | learning-protocol, tool-writer |
| `software/architecture` | architect, adr-writer, decision-logger |
| `software/discovery` | software-archeologist, retro-engineer, unknown-domain-protocol |
| `software/quality` | bdd-writer, code-reviewer |
| `infrastructure` | database-expert, gitops-expert |
| `security` | security-expert |
| `design` | ux-expert |
| `hardware` | embedded-specialist, hardware-analyst, smart-card, serial, usb-hid, bluetooth, nfc-rfid |

---

## Prerequisitos

- Python 3.11+
- `pip install cookiecutter`
- [GitHub CLI](https://cli.github.com/) instalado y autenticado (`gh auth login`) — requerido para sync de skills
- Docker (opcional, para levantar el servicio de observabilidad)

---

## Documentación

- [Arquitectura General](docs/general_architecture.md)
- [Roadmap y Visión](docs/future.md)
- [ADRs del template](docs/adr/index.md)
