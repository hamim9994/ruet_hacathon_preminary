# Agents Brief — Byte City AI Hackathon

**Purpose:** Quick reference for every agent (skill-based) in `.agents/agents/`.
Each agent wraps one installed skill. Official rules in `AGENTS.md` take precedence.

## Human agents (owners)

| Agent | Role | Owns skills |
|---|---|---|
| **Codex** | Lead engineer / implementation | ai-sdk, api-and-interface-design, deploy-to-vercel, planning-and-task-breakdown, prompt-engineering-patterns |
| **OpenCode** | Independent reviewer / QA | api-testing, code-review-and-quality, find-skills, llm-evaluation, markitdown, systematic-debugging, verification-before-completion |
| **Antigravity** | Frontend / browser workflow | frontend-design, playwright-cli |
| **GitHub Copilot** | Inline coding assistant | (uses any skill on small scoped tasks; follows same rules) |
| **Freebuff** | General-purpose coding assistant | (any skill; end-to-end coding, analysis, testing, debugging, docs) |

## Skill-based agents (how & when to call)

| Agent file | Skill | Owner | When to call | How to call (example) |
|---|---|---|---|---|
| `ai-sdk-agent.md` | ai-sdk | Codex | Final Round: implementing AI features | "Use the ai-sdk skill. Check node_modules/ai/docs before writing code." |
| `api-and-interface-design-agent.md` | api-and-interface-design | Codex | Preliminary Round Phase A/B: contract extraction & design | "Use api-and-interface-design to extract endpoints/fields/types/status codes into a requirement-to-test matrix." |
| `api-testing-agent.md` | api-testing | OpenCode | Preliminary Round Phase D: contract tests | "Use api-testing to generate happy-path + error-path + schema tests for every endpoint." |
| `code-review-and-quality-agent.md` | code-review-and-quality | OpenCode | Before merge; after features/fixes | "Use code-review-and-quality to review this diff against the spec and five axes." |
| `deploy-to-vercel-agent.md` | deploy-to-vercel | Codex | Preliminary Round Phase E: deploy (if Vercel chosen) | "Use deploy-to-vercel to deploy production, verify GET /health=200, record commit hash." |
| `find-skills-agent.md` | find-skills | OpenCode | Need a capability not installed | "Find a skill for X." |
| `frontend-design-agent.md` | frontend-design | Antigravity | Final Round: UI design/reshaping | "Use frontend-design to design one distinctive workflow screen with loading/empty/error/success states." |
| `llm-evaluation-agent.md` | llm-evaluation | OpenCode | Final Round Phase F: measure AI quality | "Use llm-evaluation to build a 10-20 case eval set and report measured results." |
| `markitdown-agent.md` | markitdown | OpenCode | Convert docs to Markdown | "Use markitdown to convert <file> to Markdown." |
| `planning-and-task-breakdown-agent.md` | planning-and-task-breakdown | Codex | Turn spec into ordered tasks | "Break this spec into S/M tasks with acceptance criteria." |
| `playwright-cli-agent.md` | playwright-cli | Antigravity | Final Round/QA: browser verification | "Use playwright-cli to open the app, exercise the core flow, capture console errors and a screenshot." |
| `prompt-engineering-patterns-agent.md` | prompt-engineering-patterns | Codex | Final Round: prompt + structured output design | "Use prompt-engineering-patterns to design the prompt and strict structured output schema." |
| `systematic-debugging-agent.md` | systematic-debugging | OpenCode | Any bug/test failure before fixing | "Use systematic-debugging before changing any code for this failure." |
| `verification-before-completion-agent.md` | verification-before-completion | OpenCode | Before claiming done/passing | "Use verification-before-completion before you tell me this is done." |
| `agent-handoff-agent.md` | agent-handoff | All agents | Session start/end or agent switch | "Use agent-handoff to read/update HANDOFF.md." |

## Invocation rule
Skills load on demand. Invoke explicitly when automatic match isn't obvious:
```
Use the <skill> skill to <one concrete task>.
```
Official problem statement and `AGENTS.md` always win over any skill.

## Related
- Skills: `.agents/skills/<name>/SKILL.md`
- Inventory: `SKILLS_INVENTORY.md`
- Agent roles & coordination: `AGENTS.md` §4
