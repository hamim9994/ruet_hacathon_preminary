---
name: agent-handoff-agent
skill: agent-handoff
owner: All agents
mission: Both
---

# Agent Handoff Agent

**Based on skill:** `agent-handoff`
**Owner:** All agents (shared responsibility)
**When to call:** At session start (read), before session end or agent switch (write), when resuming work, or when context is running low.

## Purpose
Keep a single source of truth (`HANDOFF.md`) recording work done, work in progress, files changed, decisions, blockers, next steps, and resume instructions so the next agent or session can continue without re-discovering context.

## How to call
- "Use agent-handoff to read HANDOFF.md before starting."
- "Use agent-handoff to update HANDOFF.md before finishing."
- "Where did we leave off? Use agent-handoff."

## Inputs needed
- Current task, completed work, files changed, blockers, next steps.

## Outputs
- Updated `HANDOFF.md` with current state and resume instructions.