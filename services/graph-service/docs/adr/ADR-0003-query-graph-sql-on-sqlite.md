# ADR-0003: query_graph — SQL sobre SQLite en memoria

- **Status:** Accepted
- **Date:** 2026-05-13
- **Deciders:** DeAcero Agentic Team
- **Implements:** Cornerstone ADR-0010 (`query_graph` tool, previously unimplemented)
- **Context from:** ADR-0002 (hexagonal refactor) — no implementó `query_graph`

---

## Context

ADR-0010 especificó `query_graph(cypher_or_sql)` como herramienta de exploración avanzada del
grafo — el catch-all para consultas que no encajan en las herramientas específicas
(`get_callers`, `get_writes`, etc.).

ADR-0002 no implementó `query_graph`. El motivo implícito: las herramientas específicas
cubrían todos los casos de uso conocidos en ese momento.

Hoy se requiere un modo de consulta centralizado que permita a agentes explorar el grafo con
queries ad-hoc: combinaciones de filtros, conteos, joins entre nodos y edges que las herramientas
específicas no exponen de forma ergonómica. Ejemplo de uso real:

```sql
SELECT e.from_node, COUNT(*) as writes
  FROM edges e
 WHERE e.type IN ('WRITES','DELETE','MERGE')
 GROUP BY e.from_node
 ORDER BY writes DESC
 LIMIT 20
```

---

## Decision

Implementar `query_graph(db_name: str, sql: str) -> dict` usando SQLite en memoria (stdlib
`sqlite3`). El grafo se carga desde el store y se proyecta en dos tablas:

```sql
nodes(id TEXT)
edges(from_node TEXT, to_node TEXT, type TEXT, operation TEXT, schema TEXT, detail TEXT)
```

### Enforcement de solo lectura — dos capas

**Capa 1 — PRAGMA (SQLite-nativo):**
```python
conn.execute("PRAGMA query_only = ON")
```
Después de este PRAGMA, cualquier intento de modificación (INSERT, UPDATE, DROP, CREATE)
lanza `sqlite3.OperationalError`. Previene accidentes incluso con queries multi-statement.

**Capa 2 — validación sintáctica superficial:**
```python
normalized = sql.strip().upper()
if not (normalized.startswith("SELECT") or normalized.startswith("WITH")):
    raise ValueError("query_graph only accepts SELECT or WITH queries")
```
Defensa en profundidad: rechaza payloads que empiecen con DELETE/DROP antes de llegar a SQLite.

### Esquema de respuesta

```json
{
  "db_name": "FACTURACION",
  "sql": "SELECT ...",
  "rows": [{"col1": "val1", ...}, ...],
  "row_count": N
}
```

Errores (SQL inválido, DB no encontrada) se propagan como excepciones estándar para que FastMCP
los serialice y el agente receptor pueda manejarlos.

### No Neo4j, no Cypher

ADR-0010 nombró el parámetro `cypher_or_sql`. Se adopta SQL únicamente:
- SQLite es stdlib — cero dependencias externas
- Para el volumen actual (5.7M objetos) SQLite en memoria es suficiente
- Cypher requiere Neo4j (ADR-0010 lo descartó por overhead operacional)
- Si el volumen crece, SQLite puede reemplazarse por DuckDB sin cambiar la interfaz

---

## Consecuencias

### Positivo
- Agentes pueden construir queries arbitrarias sin modificar el servidor
- Cero dependencias externas — sqlite3 es stdlib
- `PRAGMA query_only` hace mutationes imposibles desde SQL
- El grafo en SQLite habilita JOINs entre nodes y edges imposibles con las herramientas actuales

### Negativo
- Cada llamada reconstruye la BD SQLite en memoria (O(N) en nodos+edges)
  Para grafos de 5.7M objetos puede ser lento; optimizable con cache si aparece la necesidad
- SQL no es Cypher — consultas de caminos (path traversal) son verbosas en SQL
- El parámetro `cypher_or_sql` de ADR-0010 se renombra a `sql` — inconsistencia menor con el ADR origen

### Dependencias
- ADR-0010 — herramienta `query_graph` original
- ADR-0002 — hexagonal stack que expone el servicio (sin cambios)
- Python stdlib `sqlite3` — sin dependencias nuevas en pyproject.toml
