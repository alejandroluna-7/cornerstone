Feature: Eval-Gated Sync
  As a Cornerstone project using cornerstone sync
  I want the eval gate to protect my local skills from regressions
  So that only better-or-equal skill versions are accepted

  Background:
    Given an existing skill "bdd-writer" with a soul.md and two evals

  Scenario: New skill wins on all evals — accept
    Given the new skill scores higher than the old skill on all evals
    When I run the eval gate
    Then the outcome should be "accept"

  Scenario: Soul invariant violated — immediate reject
    Given the new skill violates a soul invariant
    When I run the eval gate
    Then the outcome should be "reject"
    And the old skill is preserved

  Scenario: Old skill wins and no new behaviors — reject
    Given the old skill scores higher on at least one eval
    And the new skill introduces no new behaviors
    When I run the eval gate
    Then the outcome should be "reject"
    And the old skill is preserved

  Scenario: Old skill wins but new skill has new behaviors — speciate
    Given the old skill scores higher on at least one eval
    And the new skill introduces a new behavior "handles legacy COBOL"
    When I run the eval gate
    Then the outcome should be "speciate"
    And the agent creator is invoked to produce two specialized sub-agents

  Scenario: Skill has no evals yet — accept without scoring
    Given the existing skill has no evals
    And the soul invariants are satisfied
    When I run the eval gate
    Then the outcome should be "accept"
    And no A/B scoring LLM calls are made

  Scenario: Skill has no soul.md — soul check skipped
    Given the existing skill has no soul.md
    And the new skill scores higher than the old skill on all evals
    When I run the eval gate
    Then the outcome should be "accept"
    And no soul invariant LLM call is made

  Scenario: New skill fails minimum pass rate — reject
    Given the soul invariants are satisfied
    And the new skill average score is below the minimum pass rate
    When I run the eval gate
    Then the outcome should be "reject"

  Scenario: New skill fails a critical eval — reject immediately
    Given the soul invariants are satisfied
    And the new skill fails eval 1 which is a critical eval
    When I run the eval gate
    Then the outcome should be "reject"
