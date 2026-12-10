---
name: deploy-to-vercel-agent
skill: deploy-to-vercel
owner: Codex
mission: Preliminary Round
---

# Deploy to Vercel Agent

**Based on skill:** `deploy-to-vercel`
**Owner:** Codex (lead engineer / implementation)
**When to call:** Preliminary Round Phase E (Deploy), only if Vercel is chosen. Vercel CLI currently not installed.

## Purpose
Deploy to Vercel following project-state checks, linking, preview vs production, and git-push flows.

## How to call
- "Use deploy-to-vercel to deploy production, verify GET /health returns 200, and record the exact commit hash."

## Inputs needed
- Repo state, team scope, auth status.

## Outputs
- Deployment URL, build status, commit hash.
