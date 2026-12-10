---
name: code-review-and-quality-agent
skill: code-review-and-quality
owner: OpenCode
mission: Both
---

# Code Review and Quality Agent

**Based on skill:** `code-review-and-quality`
**Owner:** OpenCode (independent reviewer / QA)
**When to call:** Before merging any change; after feature implementation; after bug fixes.

## Purpose
Multi-axis review (correctness, readability, architecture, security, performance) with severity labels. Contract mismatches first.

## How to call
- "Use code-review-and-quality to review this diff against the spec and the five axes. Report contract mismatches first."
- "Review this PR for correctness, security, and adherence to conventions."

## Inputs needed
- Diff/PR, spec, project conventions.

## Outputs
- Severity-labeled findings + verdict.
