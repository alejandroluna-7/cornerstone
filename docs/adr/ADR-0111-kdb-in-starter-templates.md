# ADR-0111: Incluir `cornerstone-kdb` en los templates de starters

- **Status:** Accepted
- **Date:** 2026-06-05
- **Author:** mcastiblanco-ext@deacero.com
- **Issue:** grupodeacero/keystone#39

---

## Contexto

`cornerstone-kdb` se añadía al `.mcp.json` como efecto secundario de `cornerstone sync` (`_inject_kdb_mcp` en `sync.py`). Ese comportamiento es imperativo, oculto y dependiente de que el usuario ejecute sync. Un proyecto recién generado no tenía la conexión al KDB hasta el primer sync.

El bloqueador era que el entry point `cornerstone-kdb` no existía (resuelto en grupodeacero/keystone#38, `ADR-0009`).

---

## Decisión

1. Añadir `cornerstone-kdb` a los `.mcp.json` de todos los starters (`base`, `pipeline`, `mcp`, `cli`, `api`, `rtk`) en el commit inicial generado.

2. Añadir `KDB_DATA_DIR=./wiki` a los `.env.example` de los starters que lo tienen (`base`, `api`, `rtk`).

---

## Consecuencias

**Positivas:**
- Todo proyecto generado tiene acceso al KDB desde el primer commit, sin pasos manuales.
- El `.mcp.json` es auditable en git — el cambio es visible, no silencioso.
- `_inject_kdb_mcp` en `sync.py` queda degradado a guardia idempotente para proyectos pre-existentes; no es el camino principal.

**Negativas / riesgos:**
- Proyectos generados antes de este cambio no reciben la entrada automáticamente — siguen dependiendo de `cornerstone sync`.
- `cornerstone-kdb` debe estar instalado (`pip install keystone`) para que el entry point exista. Sin instalación, el agente recibe error de conexión al arrancar.

---

## Referencias

- Desbloquea: grupodeacero/keystone#39
- Bloqueador resuelto: grupodeacero/keystone#38 (`cornerstone-kdb` entry point, ADR-0009)
- Corpus path: grupodeacero/keystone ADR-0008 (`KDB_DATA_DIR`)
