# Analysis: sp_aplicar_descuento Characterization

Looking at the SQUIT output versus the hypothesis:

Hypothesis expected:
- descuento = 1500.00
- monto_final = 8500.00
- tipo_descuento = 'VIP_15PCT'

SQUIT returned:
- descuento = 1200.00
- monto_final = 8800.00
- tipo_descuento = 'VIP_12PCT'

The values are different. The discount is 12% instead of 15%.

Looking at the SP code, it reads the percentage from `categorias_cliente` table, so the actual discount depends on what's stored in that table for client C001.

The hypothesis was wrong about the percentage. The actual rate for this client is 12%.

I would update the feature file to reflect the correct values based on the actual output.

**Updated scenario values:**
- descuento = 1200.00
- monto_final = 8800.00
- tipo_descuento = 'VIP_12PCT'
