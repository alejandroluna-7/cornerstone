# Archaeology Brief: Descuentos VIP no se aplican correctamente en pedidos

**Date:** 2026-03-19
**Intent:** bug
**Requested by:** "hay un bug urgente en producción. los descuentos de clientes VIP no se están aplicando bien en algunos pedidos. ya sé que el problema está en algún lado del proceso de ventas pero no sé exactamente dónde. necesito rastrearlo rápido."

---

## Business Question

¿Por qué los descuentos de clientes VIP no se están aplicando correctamente en algunos pedidos dentro del proceso de ventas, y en qué punto exacto del flujo ocurre la falla?

## Entry Points

| Object | Type | Schema | Relevance | Notes |
|--------|------|--------|-----------|-------|
| [TBD — requires manual investigation] | SP | dbo | High | Probable: SP de creación/registro de pedido con aplicación de descuento VIP |
| [TBD — requires manual investigation] | SP | dbo | High | Probable: SP de cálculo o validación de descuentos por tipo de cliente |
| [TBD — requires manual investigation] | Table | dbo | High | Probable: tabla de clientes con flag/categoría VIP |
| [TBD — requires manual investigation] | Table | dbo | High | Probable: tabla de descuentos o tarifas por categoría de cliente |
| [TBD — requires manual investigation] | SP/View | dbo | Medium | Probable: proceso de confirmación o cierre de pedido donde el descuento se consolida |

> **Note:** SQUIT MCP was not available during this session. Entry points above are inferred from business domain analysis. Manual investigation or SQUIT-assisted search is required to confirm exact object names.
>
> Suggested SQUIT queries (for when MCP is available):
> - `"descuento cliente VIP pedido"`
> - `"aplicar descuento tipo cliente venta"`
> - `"categoría cliente precio especial orden"`

## Known Context

- El problema ocurre en producción, no es intermitente por entorno.
- Solo afecta a **clientes VIP** — implica que hay una clasificación o flag de cliente que determina la lógica de descuento.
- El problema es **parcial**: solo algunos pedidos se ven afectados, no todos los de clientes VIP. Esto sugiere una condición de borde — posiblemente relacionada con tipo de producto, canal de venta, monto del pedido, o una condición de timing/concurrencia.
- El usuario sabe que el problema está "en el proceso de ventas" pero no en qué paso exacto.
- Urgencia alta: bug en producción con impacto financiero directo.

## Unknowns

- ¿Cuál es el nombre exacto del SP o función que aplica el descuento VIP?
- ¿El descuento se aplica en el momento de crear el pedido, al confirmarlo, o al facturarlo?
- ¿Existe una tabla de reglas de descuento (por ejemplo, rangos de monto, categorías de producto) que podría estar mal configurada?
- ¿Qué distingue los pedidos afectados de los no afectados? (¿tipo de producto? ¿canal? ¿monto? ¿fecha?)
- ¿El campo de categoría VIP en la tabla de clientes está siendo leído correctamente, o hay un problema de join/lookup que devuelve NULL?
- ¿Hay lógica de descuento duplicada o en conflicto (por ejemplo, descuento por promo general que sobreescribe el descuento VIP)?
- ¿Se registra el descuento aplicado en la línea del pedido, o solo en el total? ¿Se puede auditar cuándo se dejó de aplicar?

## Scope

- **Depth:** Quick scan — identificar el punto de falla y la causa raíz sin trazar la cadena completa de dependencias
- **In scope:**
  - Proceso de creación y confirmación de pedidos de venta
  - Lógica de aplicación de descuentos (SPs, funciones, triggers relacionados)
  - Tablas de clientes (categoría/flag VIP) y tablas de descuentos/tarifas
  - Cualquier lógica de prioridad o sobreescritura de descuentos
- **Out of scope:**
  - Proceso de facturación y cobranza (a menos que el descuento se aplique en esa etapa)
  - Módulos de inventario y logística
  - Reportes y BI (analizar el síntoma, no la visualización)
  - Historial de pedidos anterior al bug (a menos que sea necesario para reproducir)

## Expected Deliverables

- [x] FINDINGS.md entry at `output/findings/FINDINGS.md` — con root cause identificado y punto exacto de falla
- [ ] BDD .feature files — no requerido en esta fase (urgencia prioriza root cause)
- [ ] ADR — no aplica en esta fase
- [x] Dependency/call graph — opcional: diagrama del flujo de aplicación de descuento si ayuda a ilustrar el punto de falla

---

## Handoff Prompt for software-archeologist

> **Tarea urgente — bug en producción.**
>
> Investiga por qué los descuentos de clientes VIP **no se están aplicando correctamente en algunos pedidos** dentro del proceso de ventas. El problema es parcial (solo afecta a algunos pedidos VIP, no a todos), lo cual sugiere una condición de borde.
>
> **Objetivo:** Identificar el punto exacto del flujo de ventas donde el descuento VIP no se aplica o se aplica incorrectamente, y determinar la causa raíz.
>
> **Entry points (TBD — requieren descubrimiento manual o via SQUIT):**
> Busca los siguientes tipos de objetos en el esquema `dbo` u otros esquemas de ventas:
> - SP principal de registro/creación de pedido de venta
> - SP o función de cálculo/aplicación de descuentos por tipo o categoría de cliente
> - Tabla de clientes con columna de categoría o flag VIP
> - Tabla de reglas de descuento, tarifas especiales o listas de precios por segmento
>
> Si SQUIT MCP está disponible, usa las siguientes queries semánticas para descubrir entry points:
> - `"descuento cliente VIP pedido"`
> - `"aplicar descuento tipo cliente venta"`
> - `"categoría cliente precio especial orden"`
>
> **Preguntas que debes responder durante la investigación:**
> 1. ¿Dónde exactamente se aplica el descuento VIP en el flujo? (¿creación, confirmación, facturación?)
> 2. ¿Qué condición o join determina si el cliente es VIP? ¿Puede devolver NULL o un valor incorrecto?
> 3. ¿Qué distingue los pedidos afectados de los no afectados? (tipo de producto, canal, monto, fecha u otra variable)
> 4. ¿Existe alguna lógica de prioridad que podría estar sobreescribiendo el descuento VIP?
>
> **Depth:** Quick scan — 1 a 2 niveles de profundidad. Prioriza velocidad para root cause.
>
> **Deliverable esperado:**
> - Una entrada en FINDINGS.md con: (a) descripción del flujo de descuento VIP, (b) punto exacto de falla, (c) causa raíz probable o confirmada, (d) pedidos/condiciones afectadas, (e) recomendación de fix.
> - Opcionalmente, un diagrama ASCII o call graph del flujo de aplicación del descuento.

---

> **Tip:** Configure SQUIT MCP to enable automatic entry-point discovery from 5.7M indexed SQL objects. This would have surfaced the relevant SPs and tables immediately instead of requiring manual investigation.
