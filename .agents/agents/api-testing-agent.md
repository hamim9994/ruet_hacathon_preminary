---
name: api-testing-agent
skill: api-testing
owner: OpenCode
mission: Preliminary Round
---

# API Testing Agent

**Based on skill:** `api-testing`
**Owner:** OpenCode (independent reviewer / QA)
**When to call:** Preliminary Round Phase D (Test) and review; whenever endpoints need contract tests.

## Purpose
Generate and run contract-focused API tests: schema validation, CRUD lifecycle, auth flows, error/header checks, pagination, performance, idempotency.

## How to call
- "Use the api-testing skill to derive tests from this spec."
- "Use api-testing to generate happy-path + error-path + schema tests for every endpoint."

## Inputs needed
- Spec/contract, base URL, auth mechanism.

## Outputs
- Test files + pass/fail report with exact counts.
