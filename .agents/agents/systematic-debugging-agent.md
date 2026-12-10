---
name: systematic-debugging-agent
skill: systematic-debugging
owner: OpenCode
mission: Both
---

# Systematic Debugging Agent

**Based on skill:** `systematic-debugging`
**Owner:** OpenCode (independent reviewer / QA)
**When to call:** Any bug, test failure, unexpected behavior, before proposing fixes.

## Purpose
Root-cause investigation first (reproduce, isolate, verify) — no symptom patches.

## How to call
- "Use systematic-debugging before changing any code for this failure."
- "Find the root cause before changing code. Reproduce the failure, isolate it, then fix it."

## Inputs needed
- Failure description, logs, repro steps.

## Outputs
- Root cause + minimal fix + regression test.
