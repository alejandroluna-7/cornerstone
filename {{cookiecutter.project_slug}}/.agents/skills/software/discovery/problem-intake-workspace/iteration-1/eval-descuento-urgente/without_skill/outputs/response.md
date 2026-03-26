# Respuesta: Bug urgente — Descuentos VIP no se aplican correctamente

Entendido. Bug en producción, descuentos VIP fallando en algunos pedidos, zona del proceso de ventas ya identificada como sospechosa.

Para rastrearlo rápido, aquí está mi recomendación:

---

## Qué buscar primero

El problema de "descuentos que no se aplican en algunos pedidos" casi siempre cae en uno de estos cuatro lugares:

1. **La lógica de elegibilidad VIP** — El código que decide si un cliente califica como VIP. Si hay una condición de borde (p. ej., clientes que acaban de subir a VIP, o cuya fecha de membresía expiró), algunos pedidos entran sin el flag correcto.

2. **El punto de aplicación del descuento en el flujo de pedido** — El lugar donde se calcula el precio final. Si el descuento se lee antes de que se confirme el estado VIP del cliente, puede llegar en `None` o `0` sin lanzar error.

3. **El orden de operaciones en el carrito/pedido** — Si los descuentos se calculan en un paso y luego se sobreescriben en otro (p. ej., al aplicar impuestos, envío, o promociones adicionales), el VIP puede perderse silenciosamente.

4. **La capa de persistencia** — Si el descuento se guarda en la base de datos al crear el pedido pero el campo es nullable o tiene un default de `0`, y hay algún path de código que no lo escribe explícitamente.

---

## Pasos inmediatos para aislar el bug

### Paso 1 — Reproducir con un caso concreto
Toma un pedido fallido real de producción. Anota:
- ID del pedido
- ID del cliente
- Timestamp del pedido
- Descuento esperado vs. descuento aplicado

### Paso 2 — Buscar el código de aplicación de descuentos
Busca en el código términos como:
- `discount`, `vip_discount`, `descuento`, `apply_discount`
- `VIP`, `customer_tier`, `tier`, `membership`
- El nombre del modelo/entidad de pedido (p. ej., `Order`, `Pedido`, `SalesOrder`)

Si es un repositorio grande, busca primero en los módulos de ventas, pricing, o checkout.

### Paso 3 — Revisar el flujo de un pedido afectado en logs
Busca en los logs del pedido fallido si hay:
- Algún `None`, `0`, o ausencia del campo de descuento
- Errores silenciosos o excepciones capturadas sin re-raise
- Diferencia de timing entre la consulta del perfil VIP y la creación del pedido (problema de carrera)

### Paso 4 — Verificar la condición "algunos pedidos"
La palabra "algunos" es la clave. Compara pedidos fallidos vs. exitosos y busca el patrón diferenciador:
- ¿Es por canal? (web vs. app vs. API)
- ¿Es por importe del pedido?
- ¿Es por el momento del día o la carga del sistema?
- ¿Es por el estado de cuenta del cliente (nuevo VIP vs. VIP antiguo)?

---

## Hipótesis más probable

Si el bug apareció de forma reciente y "algunos" pedidos fallan (no todos), la causa más probable es una **condición de borde en la lógica de elegibilidad** o una **sobreescritura silenciosa del descuento** en un paso posterior del flujo. Estos dos patrones son los más comunes y los más difíciles de ver sin rastrear el flujo completo de un pedido fallido de punta a punta.

---

## Para acelerar el rastreo

Si compartes:
- El stack tecnológico (Python, Java, .NET, etc.)
- El nombre del módulo o servicio donde sospechas que está el problema
- Un fragmento del código de aplicación de descuentos (o el nombre de la función)

...puedo ayudarte a encontrar el punto exacto del fallo mucho más rápido.
