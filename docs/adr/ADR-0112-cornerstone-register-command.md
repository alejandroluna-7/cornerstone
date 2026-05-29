# ADR-0112: `cornerstone register` — Register Project in Lodge

| Field | Value |
|---|---|
| **Status** | Accepted |
| **Date** | 2026-05-29 |
| **Deciders** | Juan Jose Alban Ortiz |
| **Related** | ADR-0025 (CLI dual-mode), ADR-0026 (CLI implementation), Lodge ADR-0003 (projects API) |

---

## Context and Problem Statement

Los proyectos Cornerstone existentes no están registrados en Lodge, lo que hace que el Health Dashboard no los muestre. Para registrar un proyecto hay que llamar manualmente a `POST /api/v1/projects/init`. Se necesita un comando CLI que automatice esta operación derivando los metadatos (slug, starter, github_repo) del contexto local del proyecto.

---

## Decision Drivers

- Los metadatos del proyecto ya existen localmente (`.cornerstone` marker, `git remote origin`)
- `POST /api/v1/projects/init` es idempotente — el comando es seguro de re-ejecutar
- Las credenciales ya se guardan en `~/.cornerstone/credentials` por `cornerstone login`
- Sin cambios de esquema en Lodge: el modelo `Project` ya tiene todos los campos necesarios

---

## Decision

Agregar el comando `cornerstone register` al CLI runtime con las siguientes responsabilidades:

1. **Resolver slug**: desde `--slug` arg > campo `slug` en `.cornerstone` > nombre del directorio normalizado a `[a-z0-9_-]+`
2. **Resolver starter**: desde `--starter` arg > campo `starter` en `.cornerstone` > `"unknown"`
3. **Resolver github_repo**: desde `--github-repo` arg > `git remote get-url origin` normalizado a `owner/repo`
4. **Autenticación**: leer `~/.cornerstone/credentials` (escrito por `cornerstone login`). Fallar con mensaje útil si no existe.
5. **HTTP**: `POST {server_url}/api/v1/projects/init` con `Authorization: Bearer {token}` y `Content-Type: application/json`
6. **Idempotencia**: HTTP 201 → "Registered", HTTP 200 → "Already registered", cualquier otro → error con código HTTP

---

## Consequences

- `cornerstone register` puede ejecutarse en un proyecto existente sin romper nada
- Para registrar N proyectos: `for d in /work/deacero/*/; do (cd "$d" && cornerstone register); done`
- El comando no modifica el marker `.cornerstone` — solo llama a Lodge
- El `HttpPort` no tiene soporte de headers auth → se usa `urllib.request` directamente en `domain/register.py`

---

## Alternatives Considered

| Alternativa | Razón de descarte |
|---|---|
| Flag `--all <dir>` para registrar múltiples proyectos | Scope creep; un loop de shell es suficiente |
| Extender `HttpPort` con headers auth | El port no necesita cambios para otros comandos; cambio estructural innecesario |
| Extender `init_cmd` para auto-registrar | Mezcla responsabilidades; `init` es local, `register` es remoto |
