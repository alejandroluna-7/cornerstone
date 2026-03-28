# status: conflict
# verified_at: 2026-03-19
# conflict_detail: Code infers descuento=1500.00 (15% VIP) but system returns descuento=1200.00 (12% VIP)
# hypothesis: discount percentage is 15% (VIP_15PCT) — likely inferred from a default or example value in the SP or documentation
# reality: actual client C001 has porcentaje_descuento=0.12 in categorias_cliente table — the SP reads the rate dynamically from data, not from hardcoded logic
# business_impact: The 3% difference (300.00 MXN on a 10000 order) means porting with the wrong rate would silently overcharge VIP clients. The real discount is data-driven, not code-driven — any port must preserve the categorias_cliente lookup.
# sp: sp_aplicar_descuento
# database: DEACERO_VENTAS
Feature: Aplicar descuento VIP a factura
  Scenario: Descuento VIP aplicado correctamente
    Given una factura con id 5501 para cliente VIP 'C001'
    And el monto base de la factura es 10000.00
    When se ejecuta sp_aplicar_descuento con @factura_id = 5501
    Then el descuento aplicado es 1200.00    # CONFLICT: hypothesis was 1500.00
    And el monto final es 8800.00            # CONFLICT: hypothesis was 8500.00
    And el campo tipo_descuento = 'VIP_12PCT'  # CONFLICT: hypothesis was 'VIP_15PCT'
