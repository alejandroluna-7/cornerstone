# ADR-0065: ADR Gate — Cross-Repo Write Awareness

- **Status:** Accepted
- **Date:** 2026-05-13
- **Deciders:** jalban@deacero.ai

## Contexto

El ADR gate (`tools/adr_gate.py`) se invoca como hook `PreToolUse[Edit|Write]` global en Claude Code. Verifica si existe un ADR pendiente en `docs/adr/` del **directorio de trabajo actual** (el repo principal, `cookiecutter-agentic-ci`).

Cuando se trabaja en repos externos (e.g. `crisol-gateway`, `keystone`) desde la misma sesión de Claude Code, el gate bloquea toda escritura de `.yml`/`.yaml`/`.py`/`.sh` aunque el ADR correspondiente ya exista en el repo de destino. Esto genera friction innecesaria y obliga a usar `[skip-adr]` como workaround.

## Decisión

Añadir detección de cross-repo en `_needs_adr()`: si el `file_path` del tool call pertenece a un repo git distinto al repo actual, retornar `False` (exento del mandato).

**Lógica:**
1. `git rev-parse --show-toplevel` → root del repo actual.
2. `git -C <dir_del_archivo> rev-parse --show-toplevel` → root del repo del archivo.
3. Si difieren → cross-repo → `_needs_adr()` retorna `False`.
4. Fail-open en ambas llamadas: si git falla, no bloquear.

## Alternativas consideradas

| Alternativa | Razón de rechazo |
|-------------|-----------------|
| Requerir ADR en el repo principal para todo cambio externo | Contamina el índice de cornerstone con ADRs de otros proyectos |
| Variable de entorno `CORNERSTONE_SKIP_CROSS_REPO=1` | Requiere configuración manual; la detección automática es más robusta |
| Repo whitelist en config | Mantenimiento constante; la detección por git root es genérica |

## Consecuencias

- El gate sigue siendo efectivo para cambios dentro de `cookiecutter-agentic-ci`.
- Cambios en repos externos quedan bajo la responsabilidad del ADR gate de ese repo (si existe) o se asumen pre-aprobados.
- Sin impacto en tests existentes (`tests/test_adr_gate.py`): los casos de prueba usan paths relativos dentro del repo actual.
