Feature: CI Telemetry Event Emission
  As a CI pipeline emitting observability data
  I want emit_ci_event to fire a structured ci.run event to the telemetry service
  So that agentic session outcomes are recorded for analytics

  Scenario: No telemetry URL configured — silent no-op
    Given no AGENTIC_TELEMETRY_URL is configured
    When I call emit_ci_event with all gates passing
    Then no HTTP request should be fired

  Scenario: Telemetry URL configured — event is fired
    Given AGENTIC_TELEMETRY_URL is set to a mock endpoint
    When I call emit_ci_event with adr_gate_passed=True and tests_passed=True
    Then an HTTP POST should be made to the /v1/events endpoint

  Scenario: Network failure is silently swallowed
    Given AGENTIC_TELEMETRY_URL is set to an unreachable endpoint
    When I call emit_ci_event
    Then no exception should propagate to the caller

  Scenario: Event payload contains expected fields
    Given AGENTIC_TELEMETRY_URL is set to a mock endpoint
    When I call emit_ci_event with adr_gate_passed=True
    Then the posted JSON should contain "event_type": "ci.run"
    And the posted JSON should contain a "payload" object
    And the posted JSON should contain a "timestamp" field
