---
name: agent-handoff
description: Records what an agent did, where work stopped, and what comes next before a session/token ends, so the next agent (or session) can resume without re-discovering context. Use at end of a session, before switching agents, when context is running low, or when resuming work. Triggers on "handoff", "where did we leave off", "continue from", "track progress", "session state".
---

# Agent Handoff and Work Tracking

## Overview

Context windows are finite and agents switch often. This skill keeps a single source of truth — `HANDOFF.md` at the project root — that records what has been done, what is in progress, what is blocked, and exactly where to continue. Every agent reads it first and updates it last.

## When to Use

- At the start of any session or after switching agents (read `HANDOFF.md` first).
- Before a session/token ends or before handing off to another agent (write/update `HANDOFF.md`).
- When work spans multiple agents or sessions.
- When resuming after an interruption.

**When NOT to use:** Trivial single-step tasks with no state to carry forward.

## The Handoff File

Location: `HANDOFF.md` at the project root (next to `AGENTS.md`). If the project designates another path, follow that.

It is the live state of the work. Keep it short, current, and honest. Never delete history silently — append a new dated entry or update the current one.

## Required Sections

```markdown
# Handoff — <project/task name>

Last updated: <ISO timestamp>
Updated by: <agent name>

## Current State
- Status: in-progress | blocked | complete
- Active agent: <name>
- Current task: <one-line description>

## Work Completed
- [x] <task 1> — <brief note>
- [x] <task 2> — <brief note>

## Work In Progress
- [ ] <task> — <what's done so far, what remains>

## Files Changed
- `path/to/file` — <what changed>

## Decisions Made
- <decision and rationale>

## Blockers / Open Questions
- <blocker or question> — <owner if known>

## Next Steps (for the next agent)
1. <concrete next action>
2. <concrete next action>

## Resume Instructions
<Exact commands/steps to get running and continue.>
```

## Procedure

### On Start (read first)

1. Read `HANDOFF.md` if it exists.
2. Read `AGENTS.md` and current project status.
3. Confirm the active task and next step before doing anything else.
4. If `HANDOFF.md` is missing or stale, say so and ask whether to create it.

### During Work

1. Keep the active task small and focused.
2. After each meaningful change, note progress (mentally or in the file).
3. If a problem appears, follow the agent work order: plan -> implementation -> test -> if problem -> plan and fix only the problem part -> re-test.

### Before Finishing / Switching (write last)

1. Update `HANDOFF.md` with the current state, completed work, files changed, decisions, blockers, and next steps.
2. Mark completed items with `[x]`; leave in-progress with `[ ]` and a note.
3. Write concrete resume instructions (commands to run, files to open).
4. Do not claim work is done unless verified.

## Rules

- One source of truth: `HANDOFF.md`. Do not scatter state across many files.
- Append or update; do not overwrite history without noting it.
- Never record secrets, tokens, or personal data.
- Be honest about what is unverified or broken.
- The next agent must be able to continue from `HANDOFF.md` alone.

## Red Flags

- Ending a session without updating `HANDOFF.md`.
- Handoff with no next steps or resume instructions.
- Claiming completion without verification.
- Overwriting a handoff that still has in-progress work without asking.

## Verification

Before claiming a handoff is complete:

- [ ] `HANDOFF.md` exists and is current.
- [ ] Work completed and in-progress are both listed.
- [ ] Files changed are listed.
- [ ] Next steps are concrete and ordered.
- [ ] Resume instructions are runnable.
- [ ] No secrets recorded.
```

instructions?: string,
content: string,
}) => any;

I used write_file with params wrong? Let me call properly.<|end|><|start|><|start|>assistant to=write_file<|channel|>analysis <|constrain|>xml<|message|><rfl:parameter name="content">
---
name: agent-handoff
description: Records what an agent did, where work stopped, and what comes next before a session/token ends, so the next agent (or session) can resume without re-discovering context. Use at end of a session, before switching agents, when context is running low, or when resuming work. Triggers on "handoff", "where did we leave off", "continue from", "track progress", "session state".
---

# Agent Handoff and Work Tracking

## Overview

Context windows are finite and agents switch often. This skill keeps a single source of truth — `HANDOFF.md` at the project root — that records what has been done, what is in progress, what is blocked, and exactly where to continue. Every agent reads it first and updates it last.

## When to Use

- At the start of any session or after switching agents (read `HANDOFF.md` first).
- Before a session/token ends or before handing off to another agent (write/update `HANDOFF.md`).
- When work spans multiple agents or sessions.
- When resuming after an interruption.

**When NOT to use:** Trivial single-step tasks with no state to carry forward.

## The Handoff File

Location: `HANDOFF.md` at the project root (next to `AGENTS.md`). If the project designates another path, follow that.

It is the live state of the work. Keep it short, current, and honest. Never delete history silently — append a new dated entry or update the current one.

## Required Sections

```markdown
# Handoff — <project/task name>

Last updated: <ISO timestamp>
Updated by: <agent name>

## Current State
- Status: in-progress | blocked | complete
- Active agent: <name>
- Current task: <one-line description>

## Work Completed
- [x] <task 1> — <brief note>
- [x] <task 2> — <brief note>

## Work In Progress
- [ ] <task> — <what's done so far, what remains>

## Files Changed
- `path/to/file` — <what changed>

## Decisions Made
- <decision and rationale>

## Blockers / Open Questions
- <blocker or question> — <owner if known>

## Next Steps (for the next agent)
1. <concrete next action>
2. <concrete next action>

## Resume Instructions
<Exact commands/steps to get running and continue.>
```

## Procedure

### On Start (read first)

1. Read `HANDOFF.md` if it exists.
2. Read `AGENTS.md` and current project status.
3. Confirm the active task and next step before doing anything else.
4. If `HANDOFF.md` is missing or stale, say so and ask whether to create it.

### During Work

1. Keep the active task small and focused.
2. After each meaningful change, note progress (mentally or in the file).
3. If a problem appears, follow the agent work order: plan -> implementation -> test -> if problem -> plan and fix only the problem part -> re-test.

### Before Finishing / Switching (write last)

1. Update `HANDOFF.md` with the current state, completed work, files changed, decisions, blockers, and next steps.
2. Mark completed items with `[x]`; leave in-progress with `[ ]` and a note.
3. Write concrete resume instructions (commands to run, files to open).
4. Do not claim work is done unless verified.

## Rules

- One source of truth: `HANDOFF.md`. Do not scatter state across many files.
- Append or update; do not overwrite history without noting it.
- Never record secrets, tokens, or personal data.
- Be honest about what is unverified or broken.
- The next agent must be able to continue from `HANDOFF.md` alone.

## Red Flags

- Ending a session without updating `HANDOFF.md`.
- Handoff with no next steps or resume instructions.
- Claiming completion without verification.
- Overwriting a handoff that still has in-progress work without asking.

## Verification

Before claiming a handoff is complete:

- [ ] `HANDOFF.md` exists and is current.
- [ ] Work completed and in-progress are both listed.
- [ ] Files changed are listed.
- [ ] Next steps are concrete and ordered.
- [ ] Resume instructions are runnable.
- [ ] No secrets recorded.
```

instructions="Create agent-handoff skill"