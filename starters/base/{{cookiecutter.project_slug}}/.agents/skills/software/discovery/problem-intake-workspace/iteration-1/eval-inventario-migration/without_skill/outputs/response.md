# Respuesta: Documentación del proceso de generación de reportes de inventario

## Contexto del problema

El usuario quiere documentar el proceso de generación de reportes de inventario con el objetivo de migrarlo a dbt. Existen varios stored procedures que calculan stock disponible y mermas, pero no se tiene claridad sobre cuáles son los principales.

---

## Respuesta al usuario

Para documentar este proceso y preparar la migración a dbt, el primer paso es hacer un levantamiento estructurado de los stored procedures existentes. Aquí te propongo un plan de acción concreto:

---

### 1. Identificar los stored procedures candidatos

Como no tienes certeza de cuáles son los principales, empieza por hacer una consulta de descubrimiento directamente en SQL Server:

```sql
-- Listar todos los SPs relacionados con inventario, stock o mermas
SELECT
    OBJECT_NAME(object_id) AS nombre_sp,
    create_date,
    modify_date
FROM sys.procedures
WHERE
    LOWER(OBJECT_NAME(object_id)) LIKE '%inventario%'
    OR LOWER(OBJECT_NAME(object_id)) LIKE '%stock%'
    OR LOWER(OBJECT_NAME(object_id)) LIKE '%merma%'
    OR LOWER(OBJECT_NAME(object_id)) LIKE '%reporte%'
ORDER BY modify_date DESC;
```

Esto te dará una lista inicial ordenada por fecha de modificación, que es un proxy útil para identificar cuáles están activos.

---

### 2. Analizar dependencias y frecuencia de ejecución

Una vez con la lista, revisa qué tablas lee y escribe cada SP:

```sql
-- Ver dependencias de un SP específico
SELECT
    referenced_entity_name AS tabla_o_vista,
    referenced_minor_name  AS columna,
    is_selected,
    is_updated,
    is_insert_all
FROM sys.dm_sql_referenced_entities('dbo.NombreDelSP', 'OBJECT');
```

También es útil consultar el historial de ejecución si tienes el Query Store activo:

```sql
-- Frecuencia de ejecución desde el Query Store
SELECT
    OBJECT_NAME(qt.object_id)  AS nombre_sp,
    SUM(rs.count_executions)   AS total_ejecuciones,
    MAX(rs.last_execution_time) AS ultima_ejecucion
FROM sys.query_store_query qt
JOIN sys.query_store_plan qp ON qt.query_id = qp.query_id
JOIN sys.query_store_runtime_stats rs ON qp.plan_id = rs.plan_id
WHERE qt.object_id IS NOT NULL
GROUP BY qt.object_id
ORDER BY total_ejecuciones DESC;
```

---

### 3. Documentar cada SP con la siguiente ficha

Para cada SP candidato, llena esta ficha antes de escribir cualquier modelo dbt:

| Campo | Descripción |
|---|---|
| **Nombre** | Nombre exacto del stored procedure |
| **Propósito** | Qué calcula o produce (stock disponible, merma por periodo, etc.) |
| **Tablas de entrada** | Tablas o vistas que consume |
| **Tablas de salida** | Tablas temporales, tablas destino, o resultado set devuelto |
| **Parámetros** | Parámetros de entrada (fechas, almacenes, categorías) |
| **Frecuencia** | Con qué frecuencia se ejecuta (diario, semanal, on-demand) |
| **Consumidores** | Reportes, dashboards, o sistemas que dependen de este SP |
| **Lógica de negocio clave** | Fórmulas, reglas de negocio, casos especiales |

---

### 4. Priorizar para la migración

Una vez con las fichas, prioriza usando esta matriz:

| Criterio | Peso | Pregunta |
|---|---|---|
| Frecuencia de ejecución | Alto | ¿Se ejecuta todos los días? |
| Complejidad lógica | Medio | ¿Tiene más de 100 líneas de lógica de negocio real? |
| Número de consumidores | Alto | ¿Lo usan múltiples reportes o sistemas? |
| Estabilidad | Medio | ¿Ha cambiado poco en los últimos 6 meses? |

Los SPs con alta frecuencia y muchos consumidores son los mejores candidatos para la primera iteración de migración a dbt, ya que el impacto del incremento en performance y mantenibilidad será más visible.

---

### 5. Estructura sugerida en dbt

Una vez identificados los SPs principales, la estructura de modelos dbt típica para este dominio sería:

```
models/
  staging/
    stg_movimientos_inventario.sql   -- limpieza de tabla de movimientos cruda
    stg_productos.sql                -- catálogo de productos
    stg_almacenes.sql                -- catálogo de almacenes
  intermediate/
    int_stock_acumulado.sql          -- lógica de acumulación de entradas/salidas
    int_mermas_clasificadas.sql      -- clasificación y agrupación de mermas
  marts/
    fct_stock_disponible.sql         -- stock disponible por producto y almacén
    fct_mermas_periodo.sql           -- mermas por periodo y categoría
    dim_productos.sql                -- dimensión de productos enriquecida
```

---

### Siguiente paso recomendado

El siguiente paso concreto es ejecutar las dos primeras consultas de descubrimiento en tu instancia SQL Server y traer la lista resultante. Con eso, podemos:

1. Identificar los 3-5 SPs más relevantes.
2. Leer el codigo fuente de cada uno.
3. Mapear las transformaciones a modelos dbt con tests de paridad (para validar que los resultados de dbt coinciden con los del SP original).

Si tienes acceso al código fuente de los SPs, compartir uno o dos de los principales permitiría acelerar el mapeo a modelos dbt.
