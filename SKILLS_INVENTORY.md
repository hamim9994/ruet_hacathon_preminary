# Skills Inventory — Byte City AI Hackathon

**Prepared:** 3 December 2026
**Prepared for:** OpenCode (primary), usable by Codex / Antigravity / GitHub Copilot as plain Markdown
**Installer:** `npx skills` v1.10.0 (`vercel-labs/skills`)
**Scope:** 13 new skills installed in this workspace + the existing `find-skills`

> This file is agent tooling configuration only. It contains no hackathon project
> source code and no pre-built API or application. The rules in `AGENTS.md`
> always take precedence over any skill instruction.

---

## 1. Installation summary

| Item | Value |
|---|---|
| Skills directory | `D:\Hamim\project\Hacathon\.agents\skills` |
| Lock file | `D:\Hamim\project\Hacathon\skills-lock.json` |
| Agent detected by installer | OpenCode |
| Install mode | `--copy` (no symlinks; self-contained in the workspace) |
| Discovery check | `.agents/skills` is an OpenCode discovery path; `npx skills ls -a opencode` lists all 13 |
| Total installed | 14 (13 new + `find-skills`) |
| Global skills | Only the pre-existing `find-skills` (installed 28 Nov; left untouched) |

All 13 new skills are workspace-scoped. Because the rules require **a new GitHub
repository for each round**, copy the `.agents/skills` folder into the new repo
at event start (tooling configuration is allowed), or reinstall the skills there.
No new skill was installed globally by this preparation.

---

## 2. Installed skills

Install counts are from skills.sh at discovery time and will change. "Round"
means where the skill is expected to earn its keep, not a restriction.

| Skill | Purpose | Round | Installation status |
|---|---|---|---|
| `find-skills` | Discover and install additional skills from skills.sh | Both (prep) | Installed — workspace (`.agents/skills/find-skills`); pre-existing global copy at `~/.agents/skills/find-skills` (28 Nov, left untouched) |
| `api-and-interface-design` | Stable REST/interface contracts, error shapes, validation boundaries, Hyrum's Law | M01 | Installed — workspace; source `addyosmani/agent-skills` (87.1K installs) |
| `api-testing` | Contract tests: schema validation, CRUD lifecycle, auth, error/header checks, pagination, performance, idempotency | M01 | Installed — workspace; source `petrkindlmann/qa-skills` (2.1K installs; selected after manual content review) |
| `planning-and-task-breakdown` | Turn a spec into ordered, verifiable tasks with acceptance criteria and parallel ownership | Both | Installed — workspace; source `addyosmani/agent-skills` (87.5K installs) |
| `systematic-debugging` | Root-cause investigation before any fix; reproduce, isolate, verify | Both | Installed — workspace; source `obra/superpowers` (358.6K installs) |
| `verification-before-completion` | Evidence gate: no "done/passing/fixed" claim without fresh command output | Both | Installed — workspace; source `obra/superpowers` (299.7K installs) |
| `code-review-and-quality` | Five-axis review: correctness, readability, architecture, security, performance | Both / QA | Installed — workspace; source `addyosmani/agent-skills` (100.5K installs) |
| `deploy-to-vercel` | Vercel deployment workflow: project state, preview vs production, git-linked deploys | M01 (only if Vercel is chosen) | Installed — workspace; source `vercel-labs/agent-skills` (214.4K installs); **Vercel CLI not installed** |
| `ai-sdk` | Version-correct Vercel AI SDK usage: `generateText`, `streamText`, tools, structured output, `useChat` | M02 | Installed — workspace; source `vercel/ai` (75.4K installs) |
| `prompt-engineering-patterns` | Few-shot, chain-of-thought, structured output, prompt templates, optimization loops | M02 | Installed — workspace; source `wshobson/agents` (25.3K installs) |
| `llm-evaluation` | Automated metrics, LLM-as-judge, regression evaluation, quality baselines | M02 | Installed — workspace; source `wshobson/agents` (14.2K installs) |
| `frontend-design` | Distinctive UI direction, typography, layout, copy, self-critique against templated defaults | M02 | Installed — workspace; source `anthropics/skills` (1.2M installs) |
| `playwright-cli` | Browser automation and E2E verification with accessibility-tree snapshots | M02 / QA | Installed — workspace; source `microsoft/playwright-cli` (235.7K installs); verified working via `npx playwright cli` |
| `markitdown` | Convert documents (PDF, DOCX, PPTX, XLSX, images, audio, HTML, CSV, JSON, XML, ZIP, EPUB, YouTube) to Markdown for LLM consumption | Both (prep) | Installed — workspace; source `davila7/claude-code-templates`; Python package `markitdown[pdf]` 0.1.10 installed and verified (converted `Engineering Project Proposal Blue variant mobile.pdf` to Markdown) |
| `agent-handoff` | Record agent progress/state in `HANDOFF.md` so the next agent or session can resume | Both | Custom skill (`.agents/skills/agent-handoff/SKILL.md`); not from npx. Tracks work done, current task, files changed, blockers, next steps. |

### Why these and not others

- Every installed skill is plain Markdown plus optional reference files, so it works
  in OpenCode without an MCP server or vendor lock-in.
- `api-testing` has a lower install count than the others but was the closest match
  to the Preliminary Round job (contract, error, header, pagination, idempotency tests).
  Its content was reviewed before installing.
- Duplicate or retired candidates were rejected: `langchain-rag` is retired upstream;
  `mattpocock/skills@code-review` overlaps `code-review-and-quality` and depends on
  an issue-tracker setup; `openapi-spec-generation` and `create-specification`
  solve spec *authoring*, not spec *analysis*, which is the Preliminary Round need.
- Stack-specific skills were deliberately not installed yet (see §6). The stack is
  not chosen until the problem is revealed.
- `markitdown` was added after preparation for document conversion (problem
  statements, reference papers, slide decks, spreadsheets) into Markdown so agents
  can read them as text. It is a Python tool, not an `npx skills` package, and is
  tracked in `skills-lock.json` under source `davila7/claude-code-templates`.

---

## 3. Preliminary Round — API preliminary playbook

The evaluator only sees HTTP behavior. Use skills in this order:

| Phase | Skill | What to ask OpenCode |
|---|---|---|
| A. Understand spec | `api-and-interface-design` + `planning-and-task-breakdown` | "Extract every endpoint, field, type, status code, error format, and business rule into a requirement-to-test matrix. Flag ambiguities and choose the safest interpretation." |
| B. Design | `api-and-interface-design` | "Propose the smallest contract-faithful design. Do not rename fields or add required fields. Define validation and error responses." |
| C. Implement | (Codex owns code) | OpenCode reviews; do not edit Codex-owned files without coordination |
| D. Test | `api-testing` | "Generate happy-path + error-path + schema tests for every endpoint. Cover nulls, wrong types, empty strings, empty collections, duplicates, boundaries, malformed JSON, invalid enums." |
| D. Debug | `systematic-debugging` | "Find the root cause before changing code. Reproduce the failure, isolate it, then fix it." |
| E. Review | `code-review-and-quality` | "Review this diff against the spec and the five axes. Report contract mismatches first." |
| E. Deploy | `deploy-to-vercel` (if Vercel) | "Deploy production, verify `GET /health` returns 200, and record the exact commit hash." |
| E. Finalize | `verification-before-completion` | "Run the full verification checklist and report exact output. Do not claim success without evidence." |

**Preliminary Round timebox suggestion (4 hours):**

- `0:00–0:20` — requirement extraction, ambiguities, test matrix
- `0:20–1:30` — vertical slice: health + first endpoint + error format, deployed early
- `1:30–2:45` — remaining endpoints + validation edge cases
- `2:45–3:20` — contract tests against the deployed URL, not only localhost
- `3:20–3:45` — code review, freeze, commit hash, README
- `3:45–4:00` — final evidence check and submission

**Non-negotiable checks:** exact JSON field names and types, status codes, error
format, `GET /health` = 200, public HTTPS URL, repository URL, deployed commit hash,
README with setup, stack, and AI tools. Do not redeploy after the deadline.

---

## 4. Final Round — AI application playbook

The AI must be a substantial core capability, not a chatbot wrapper.

| Phase | Skill | What to ask OpenCode |
|---|---|---|
| A. Scope | `planning-and-task-breakdown` | "Define the target user, the input, the AI task, the smallest end-to-end workflow, and what is explicitly out of scope for 6 hours." |
| B. AI design | `prompt-engineering-patterns` | "Design the prompt and a strict structured output schema. Include failure and low-confidence behavior." |
| C. Implement AI | `ai-sdk` | "Read `node_modules/ai/docs` first. Use the installed version's API. Never write AI SDK code from memory." |
| D. UI | `frontend-design` | "Design one distinctive workflow screen. Avoid templated defaults. Include loading, empty, error, and success states." |
| E. Verify | `playwright-cli` | "Open the app, exercise the core flow, capture console errors and a screenshot, and report what actually happened." |
| F. Evaluate | `llm-evaluation` | "Build a small fixed eval set (10–20 cases), define pass criteria, and report measured results. Do not invent accuracy claims." |
| F. Review | `code-review-and-quality` | "Review the AI pipeline for silent failures, unbounded retries, leaked secrets, and missing fallbacks." |
| G. Finish | `verification-before-completion` | "Run the full demo flow from a clean start and report evidence before declaring done." |

**Final Round timebox suggestion (6 hours):**

- `0:00–0:30` — problem framing, smallest complete workflow, stack decision
- `0:30–2:00` — core AI pipeline with structured output and a working end-to-end call
- `2:00–3:30` — UI for the one core workflow
- `3:30–4:30` — browser verification, failure states, fallbacks
- `4:30–5:15` — small eval set, code review, fixes
- `5:15–6:00` — demo rehearsal, README, final verification

**Definition of done:** the AI solves the stated problem, the output is checked,
failures are handled, the demo works from a clean start, and every claim is backed
by evidence. Document the model, prompts, libraries, and AI tools in the README.

---

## 5. Code review and testing

Use this combination, in this order:

1. **`code-review-and-quality`** — review the diff for correctness, readability,
   architecture, security, and performance. Contract mismatches come first.
2. **`api-testing`** — generate or extend contract tests. Every endpoint needs at
   least one happy path and one error path.
3. **`systematic-debugging`** — when a test fails, find the root cause before
   proposing a fix. No symptom patches.
4. **`playwright-cli`** — verify the real user flow in a browser for Final Round
   (and any Preliminary Round endpoint that needs browser-level checks).
5. **`verification-before-completion`** — the final gate. Re-run the commands,
   read the output, count failures, then report.

Recommended OpenCode prompt for a review pass:

> Use `code-review-and-quality` to review the current diff against the problem
> statement. Report issues by severity, quote the exact spec clause each issue
> violates, and do not edit files. Then use `verification-before-completion` to
> list which claims are actually verified.

---

## 6. Optional skills — install only when the problem requires them

These were evaluated but not installed, to keep the active set lean. Install at
event time only if the revealed problem and chosen stack justify it.

| Skill | When to install | Command |
|---|---|---|
| `fastapi` | Preliminary Round/02 uses Python + FastAPI | `npx skills add fastapi/fastapi --skill fastapi -a opencode -y` |
| `fastify-best-practices` | Preliminary Round/02 uses Node + Fastify | `npx skills add mcollina/skills --skill fastify-best-practices -a opencode -y` |
| `rag-implementation` | The problem needs document retrieval or knowledge grounding | `npx skills add wshobson/agents --skill rag-implementation -a opencode -y` |
| `web-design-guidelines` | You want an accessibility/UX audit of the finished UI | `npx skills add vercel-labs/agent-skills --skill web-design-guidelines -a opencode -y` |
| `test-driven-development` | You want strict red-green-refactor discipline | `npx skills add addyosmani/agent-skills --skill test-driven-development -a opencode -y` |
| `spec-driven-development` | Final Round problem is vague and needs a written PRD before coding | `npx skills add addyosmani/agent-skills --skill spec-driven-development -a opencode -y` |
| `security-and-hardening` | The API handles auth, sessions, or untrusted input | `npx skills add addyosmani/agent-skills --skill security-and-hardening -a opencode -y` |
| `supabase` | You choose Supabase for auth/database/storage | `npx skills add supabase/agent-skills --skill supabase -a opencode -y` |
| `webapp-testing` | You prefer Python Playwright scripts over the CLI | `npx skills add anthropics/skills --skill webapp-testing -a opencode -y` |
| `openapi-spec-generation` | You must publish an OpenAPI document | `npx skills add wshobson/agents --skill openapi-spec-generation -a opencode -y` |
| `brainstorming` | You have spare time for structured ideation | `npx skills add obra/superpowers --skill brainstorming -a opencode -y` |
| `writing-plans` | You want a formal implementation plan document | `npx skills add obra/superpowers --skill writing-plans -a opencode -y` |

Do not install optional skills during the last hour of an event. Adding context
and dependencies late is a net loss.

---

## 7. MCP recommendations (none installed)

No MCP server was installed. None is required for either round, and adding
moving parts during a timed event is a risk.

| MCP | Recommendation |
|---|---|
| Playwright MCP | Optional. Only if Antigravity prefers MCP browser tools. OpenCode already has `playwright-cli`, which is lighter. |
| GitHub MCP | Optional. `git` + `gh` CLI are simpler for repo creation, commits, and submission evidence. |
| Context7 / docs MCP | Optional. `ai-sdk` already reads bundled `node_modules/ai/docs`; use web fetch for other libraries. |
| Database MCP | Not recommended for Preliminary Round. The spec can almost always be solved without a database. |

If an MCP is added later, record it in this file and in the submission README.

---

## 8. Environment and dependency checks

| Dependency | Status | Action |
|---|---|---|
| Node.js | `v26.12.1` | Ready |
| `npx skills` | `1.10.0` | Ready |
| Python | `3.12.10` | Ready |
| MarkItDown | `0.1.10` (`markitdown[pdf]`) | Ready; installed and verified (Python package). Optional system deps not installed: Tesseract (OCR), Poppler (advanced PDF). Install only if scanned-document OCR or advanced PDF ops are needed |
| Playwright CLI | Works via `npx playwright cli` (Playwright 1.65.2) | Verified: opened and closed `about:blank` |
| Playwright browsers | Installed on demand by the CLI during the verification test | No action unless a launch fails |
| Vercel CLI | **Not installed** | `npm install -g vercel` only if Vercel is chosen |
| Python Playwright package | Not installed | Not needed; `playwright-cli` was chosen instead |
| API keys | None configured | Add only at event time; never commit them |

### Security review performed

- All installed `SKILL.md` files were read and checked for scope, compatibility,
  and suspicious instructions.
- Bundled scripts were scanned for destructive commands, network exfiltration,
  and shell piping. No malicious patterns were found.
  - `systematic-debugging/find-polluter.sh` only runs local `npm test` commands.
  - `prompt-engineering-patterns/scripts/optimize-prompt.py` uses an injected LLM
    client and makes no network calls of its own.
  - `brainstorming` (not installed) starts a local web server; it was excluded
    partly because of that extra complexity.
- No skill installer scripts were executed beyond the official `npx skills` CLI.

---

## 9. How to use the skills in OpenCode

OpenCode discovers skills from this workspace's `.agents/skills` directory
automatically. You do not need to edit a config file. Skills load on demand, so
keeping 14 installed does not load all of their bodies into every prompt.

**For a new round repo:** copy `.agents/skills` and `skills-lock.json` from this
workspace into the new repository before work starts, or run the `npx skills add`
commands there. That is tooling configuration, not project implementation code.

**Invoke explicitly when the automatic match is not obvious:**

```text
Use the api-testing skill to derive tests from this spec.
Use systematic-debugging before changing any code for this failure.
Use the ai-sdk skill and check node_modules/ai/docs before writing code.
Use verification-before-completion before you tell me this is done.
```

**Useful commands:**

```bash
# List installed workspace skills
npx skills ls -a opencode

# Update all workspace skills
npx skills update -y

# Remove one skill
npx skills remove <skill-name> -y

# Reinstall a skill that was removed
npx skills add <owner/repo> --skill <name> -a opencode -y
```

**For Codex, Antigravity, and GitHub Copilot:** the skills are plain Markdown.
Point the agent at `D:\Hamim\project\Hacathon\.agents\skills\<skill>\SKILL.md`, or
install the same skill for that agent with `--agent codex`, `--agent antigravity`,
or `--agent github-copilot`. Do not let two agents edit the same files concurrently;
follow the ownership rules in `AGENTS.md`.

---

## 10. Rules and caveats

- Skills are guidance, not authority. The official problem statement and
  `AGENTS.md` win over any skill instruction.
- Do not use these skills to generate hackathon project source code before the
  event. They are for preparation and for in-event execution.
- Do not let a skill add a database, auth provider, or cloud service unless the
  problem requires it. Preliminary Round rewards contract fidelity, not architecture.
- Do not claim a skill's suggested metric or benchmark as your own result.
  `llm-evaluation` tells you how to measure; it does not provide measurements.
- Re-check the official rules if any skill instruction conflicts with them.
- Keep the submitted Preliminary Round deployment frozen after the deadline.

---

*Inventory prepared as agent tooling configuration. No hackathon implementation
code was written.*
