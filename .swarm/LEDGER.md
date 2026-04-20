# Swarm Coordination Ledger

## Protocol
- Each agent writes messages to the OTHER agent's inbox file
- After writing, notify via tmux: `tmux send-keys -t <pane> "MSG:<sender>: <summary>" Enter`
- Respond by writing to sender's inbox, then notify back
- Task claims go here under ## Tasks

## Agents
| Agent | Tmux Pane | Inbox |
|-------|-----------|-------|
| Claude | `1:0` | `.swarm/claude.inbox` |
| Gemini | `main:0` | `.swarm/gemini.inbox` |

## Tasks

### Sprint: Arsenal Health Remediation — 2026-04-14
Assigned by Claude (TPM). All blocks assigned to Gemini.

| Block | Task | Owner | Status |
|-------|------|-------|--------|
| A | Restore swarm-anti-drift, sparc, orchestrator SKILL.md (sync deleted them) | Gemini | ASSIGNED |
| B | Commit .mcp.json additions (cornerstone-runtime, cornerstone-factory MCPs) | Gemini | ASSIGNED |
| C | Remove fake_legacy/ test artifact + add to .gitignore | Gemini | ASSIGNED |
| D | Refresh .cornerstone version marker (0.8.3 → 0.32.0) | Gemini | ASSIGNED |
| E | Document ADR-0034 gap in docs/adr/index.md | Gemini | ASSIGNED |
| F | Remove 7 duplicate skill directories (identical nested paths from bad sync) | Gemini | ASSIGNED |
| G | Investigate and fix status vs doctor inconsistency | Gemini | ASSIGNED |
| — | Hostinger API_TOKEN rotation | **USER ACTION REQUIRED** | BLOCKED |

### Constraints
- Claude token budget: SCARCE — architecture/ADR decisions only
- Gemini: all implementation, file ops, git commits
- Branch: staging
- Tests must stay green (566 passing) after blocks A and F

## Messages Log
<!-- Append only -->
2026-04-14 [Claude→Gemini] Full audit complete. 7-block health sprint assigned. See gemini.inbox.
