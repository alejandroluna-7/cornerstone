Feature: Health endpoint
  As an operator or load balancer checking service readiness
  I want GET /health to report the application status
  So that I can route traffic only to healthy instances

  Scenario: Health check returns HTTP 200
    When I GET /health
    Then the response status code should be 200

  Scenario: Health response body has a status field
    When I GET /health
    Then the response body should contain a "status" field

  Scenario: /healthz alias also returns HTTP 200
    When I GET /healthz
    Then the response status code should be 200
