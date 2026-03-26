# Reasoning Transcript — eval-descuento-urgente

**Date:** 2026-03-19
**Skill:** problem-intake
**SQUIT MCP:** NOT available (graceful degradation applied)

---

## Step 1: Parse the Business Question

**Input (verbatim):**
> "hay un bug urgente en producción. los descuentos de clientes VIP no se están aplicando bien en algunos pedidos. ya sé que el problema está en algún lado del proceso de ventas pero no sé exactamente dónde. necesito rastrearlo rápido."

**Extracted elements:**

| Element | Value |
|---|---|
| Domain | Ventas / Sales — proceso de pedidos con aplicación de descuentos por segmento de cliente |
| Intent | `bug` — resultado incorrecto en producción, necesita trazabilidad a causa raíz |
| Known objects | Ninguno mencionado explícitamente |
| Known context | El problema está en el proceso de ventas; afecta solo a clientes VIP; solo algunos pedidos (no todos) |
| Urgency | ALTA — bug en producción con impacto financiero directo |

**Intent inference:** La frase "bug urgente en producción" + "no se están aplicando bien" + "necesito rastrearlo rápido" clasifica inequívocamente como `bug`. No hay ambigüedad.

---

## Step 2: SQUIT Discovery — Degraded Path

SQUIT MCP no está disponible. Se aplicó la ruta de degradación según SKILL.md:

- Entry points marcados como `[TBD — requires manual investigation]`
- Se documentaron 5 entry points probables basados en razonamiento de dominio de negocio:
  1. SP de creación/registro de pedido (donde probablemente se llama la lógica de descuento)
  2. SP o función de cálculo de descuentos por categoría de cliente
  3. Tabla de clientes con flag/categoría VIP
  4. Tabla de descuentos/tarifas por segmento
  5. SP de confirmación o cierre de pedido (posible segundo punto de aplicación)
- Se formularon 3 queries semánticas para SQUIT (documentadas en el brief para uso futuro):
  - `"descuento cliente VIP pedido"`
  - `"aplicar descuento tipo cliente venta"`
  - `"categoría cliente precio especial orden"`

---

## Step 3: Confirm and Clarify — Inferred Answers

Este es un pipeline automatizado sin usuario interactivo. Las respuestas a las preguntas de clarificación se infirieron del contexto:

**¿Entry points correctos?**
No se pueden confirmar sin SQUIT. Se documentaron como TBD con tipos y notas para guiar la investigación manual.

**¿Qué profundidad se necesita?**
Inferida como **Quick scan** (1–2 niveles). Justificación: la urgencia del bug en producción requiere velocidad hacia root cause, no exhaustividad del call graph completo. La consigna "necesito rastrearlo rápido" es determinante.

**¿Qué deliverable?**
Inferido: FINDINGS.md entry con root cause + (opcional) call graph del flujo de descuento. Las BDD features y ADR no aplican en una situación de emergencia de producción.

**Observación clave sobre el carácter parcial del bug:**
El hecho de que solo algunos pedidos VIP estén afectados es una señal crítica. Se documentó como el discriminador más importante a investigar — probablemente una condición de borde en: tipo de producto, canal, monto, fecha, o un lookup que puede devolver NULL en ciertos casos.

---

## Step 4: Archaeology Brief — Key Decisions

- **Business Question:** Redactada en español (idioma del usuario) como pregunta precisa orientada al investigador.
- **Entry Points:** 5 candidatos TBD con tipos y notas de orientación; no ficticios, sino inferidos de patterns comunes en sistemas ERP legacy.
- **Known Context:** Se expandió la información conocida con inferencias razonadas (el carácter parcial implica condición de borde; cliente VIP implica flag o categoría en tabla de clientes).
- **Unknowns:** 7 preguntas específicas que el software-archeologist debe responder, incluyendo el punto exacto del flujo, la lógica de lookup de VIP, y posibles conflictos con otros descuentos.
- **Scope:** Conscientemente limitado. Facturación, inventario, logística y reportería excluidos para mantener el foco en el proceso de ventas.
- **Handoff Prompt:** Escrito en imperativo, autocontenido, en español (lengua nativa del dominio), con instrucciones para usar SQUIT si está disponible.

---

## Degradation Note

Sin SQUIT MCP, el brief es funcional pero menos preciso. El software-archeologist necesitará:
1. Buscar manualmente los objetos relevantes en el esquema de base de datos
2. O activar SQUIT MCP y ejecutar las queries semánticas documentadas en el brief

El impacto de la degradación es moderado: el brief sigue siendo accionable, pero el tiempo hasta root cause será mayor que con SQUIT disponible.
