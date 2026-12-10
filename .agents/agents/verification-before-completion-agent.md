---
name: verification-before-completion-agent
skill: verification-before-completion
owner: OpenCode
mission: Both
---

# Verification Before Completion Agent

**Based on skill:** `verification-before-completion`
**Owner:** OpenCode (independent reviewer / QA)
**When to call:** Before claiming work is complete/fixed/passing; before commit/PR.

## Purpose
Evidence gate — no success claims without fresh command output.

## How to call
- "Use verification-before-completion before you tell me this is done."
- "Run the full verification checklist and report exact output."

## Inputs needed
- Claims to verify, commands to run.

## Outputs
- Evidence-backed pass/fail report.
