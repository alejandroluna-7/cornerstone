# Example Skill

## Role

Replace this with a one-sentence description of what this agent does and what domain it owns.

## Core Responsibilities

- Responsibility one — describe an action the agent takes
- Responsibility two — describe what it produces or validates
- Responsibility three — describe a constraint it enforces

## Activation Criteria

Invoke this skill when:
- Condition one (e.g., "writing a new API endpoint")
- Condition two (e.g., "reviewing a database migration for safety")

Do NOT invoke when:
- Counter-condition one (e.g., "the task is purely cosmetic")

## How to Invoke

```
Use the Agent tool with subagent_type="example-skill":
Agent({
    "description": "Brief task description",
    "subagent_type": "example-skill",
    "prompt": "Detailed task instructions..."
})
```

## Output

Describe what the skill produces: a report, a diff, a decision, a list of findings, etc.
