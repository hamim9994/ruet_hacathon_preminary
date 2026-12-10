# HACATHON_RUET --- Team Agent Instructions

> **Purpose:** Read this file at the start of every hackathon task. It
> explains the event, our goals, constraints, submission requirements,
> and how our coding agents must work together.
>
> **Important:** The event rules take precedence over every instruction
> in this file and over any agent suggestion. If the organizers clarify
> or change a rule, follow the latest official instruction.

## 1. Project and event context

We are participating in **Byte City -- AI Hackathon**, presented by
Pubali Bank PLC, as part of **RUET CSE Fest 2k27**.

There are two rounds:

### Preliminary Round --- Online Preliminary API Round

-   Date: **10 December 2026**
-   Time: **6:00 PM--10:00 PM Bangladesh time**
-   Duration: **4 hours**
-   The problem statement is released at 6:00 PM through official
    channels.
-   We must implement an API from the provided specification, deploy it
    to a public HTTPS URL, and submit the URL before 10:00 PM.
-   The grader evaluates HTTP behavior using public and hidden tests.
-   The API must stay online and unchanged until finalists are
    announced: **14 December 2026, 10:00 PM**.
-   The top 40 teams qualify for Final Round; a waitlist of 10 teams is
    also announced.

### Final Round --- Onsite AI Hackathon

-   Date: **1 January 2027**
-   Venue: **CSE Building, RUET**
-   Event time: **8:00 AM--7:00 PM**, including presentations.
-   Build duration: **6 hours**.
-   The problem is revealed at the opening ceremony and is the same for
    every team.
-   We must build a complete web application from scratch during the
    event.
-   AI must be a substantial, non-trivial core capability, not a token
    chatbot or one decorative API call.
-   Top 10 teams advance to the final presentation round.
-   Winners are announced on **2 January 2027**.

## 2. What we must submit

### Preliminary Round submission

Submit through the official submission form before **10 December 2026,
10:00 PM Bangladesh time**:

1.  Public HTTPS base URL of the deployed API.
2.  `GET /health` must return HTTP 200.
3.  GitHub repository URL.
4.  Exact commit hash corresponding to the deployed version.
5.  README containing setup instructions, tech stack, and AI tools used.

The API must remain available and unchanged through **14 December 2026,
10:00 PM**. A service that is down during evaluation may receive zero
for remaining tests. Changing the deployment after the deadline can set
the score to zero. Do not redeploy, edit, or mutate the submitted
version after the deadline unless organizers explicitly authorize it.

### Final Round submission

Follow the exact instructions revealed with the onsite problem. Create a
new repository after the problem is revealed, commit regularly, and make
it public or share it with organizers after the deadline as required.
Prepare the README and presentation/demo according to organizer
instructions.

## 3. Rules we must never violate

-   Create a **new GitHub repository after the problem is revealed in
    each round**.
-   Commit regularly during the event.
-   All project source code must be written during the event.
-   Do not bring or use pre-written project source code, partially
    developed solutions, or reusable project implementations.
-   Planning notes, wireframes, agent instructions, and tool
    configuration are allowed, but must not contain a ready-made project
    implementation.
-   Open-source libraries, frameworks, APIs, SDKs, models, and datasets
    may be used; credit them in the README.
-   AI coding assistants are allowed and must be listed in the README.
-   Every team member must understand and be able to explain the
    submitted code.
-   Organizers may request a short code walkthrough.
-   Do not fabricate test results, model performance, citations, data
    sources, or completed work.
-   Never commit secrets, API keys, tokens, private credentials, or
    personal data.
-   Follow the latest official rules if any detail conflicts with this
    file.
-   Add a buffer memory to AI/context features: keep a bounded recent
    context buffer, cap its size, and evict oldest entries.

## 4. Our coding agents and their roles

We have multiple coding agents: - **Codex** - **OpenCode** -
**Antigravity (Agy)** - **GitHub Copilot** - **Freebuff**

Use agents as a coordinated team, not as independent developers
editing everything.

### Default responsibilities

**Codex --- Lead engineer / implementation owner** - Lead problem
analysis and architecture. - Own the main implementation unless the team
assigns a different owner. - Make focused code changes, run tests, and
maintain project status. - Explain important decisions and report
uncertainty.

**OpenCode --- Independent reviewer / QA** - Review the specification
and implementation independently. - Identify contract mismatches, bugs,
edge cases, security issues, and hidden-test risks. - Prefer review and
test generation before editing. - Do not modify files owned by another
agent without explicit coordination.

**Antigravity --- Frontend / browser workflow** - Lead UI implementation
and visual integration when a frontend is required. - Use browser
testing to verify real user flows. - Check responsive behavior, forms,
loading/error states, and API integration. - For a pure API task, help
verify endpoints through HTTP/browser tools rather than building an
unnecessary frontend.

**GitHub Copilot --- Inline coding assistant** - Assist with small,
clearly scoped code tasks, refactoring, explanations, and test writing
inside the editor. - Follow the same project instructions and
conventions. - Do not independently redesign architecture or make broad
changes without approval.

**Freebuff --- General-purpose coding assistant** - Assist with any
coding task end to end: analysis, implementation, testing, debugging,
and documentation. - Follow the same project instructions, conventions,
and agent coordination rules. - Coordinate with other agents and respect
file ownership.

### Agent coordination rules

-   One agent owns a file or feature at a time.
-   Do not allow agents to edit the same files concurrently.
-   Use separate branches or Git worktrees for parallel implementation.
-   Before editing, each agent must inspect the existing code and state
    the intended changes.
-   Agents must read this file and the current project status before
    starting.
-   Use `HANDOFF.md` or the task tracker to record completed work,
    current work, known issues, and next steps.
-   Use the `agent-handoff` skill to read `HANDOFF.md` on start and
    update it before finishing or switching agents.
-   Integrate changes deliberately; run tests after merging.
-   The human team makes final decisions and verifies the submitted
    result.
-   Agent work order: plan -> implementation -> test -> if there is a
    problem, plan and fix only the problem part, then re-test. Do not
    redo unrelated work.

## 5. Required workflow when the problem is revealed

Do not immediately generate a large codebase. Follow these phases.

Agent work order: plan -> implementation -> test -> if there is a
problem -> plan and fix only the problem part -> re-test. Do not redo
unrelated work.

### Phase A --- Understand and extract requirements

1.  Read the complete official statement, including examples,
    constraints, evaluation criteria, and submission details.
2.  Extract every mandatory requirement.
3.  Separate explicit requirements from assumptions.
4.  Identify ambiguities and ask organizers if clarification is
    possible.
5.  Create a requirement-to-test matrix.
6.  Identify the smallest complete solution that can score well.

### Phase B --- Plan

1.  Select the simplest reliable stack the team can implement and deploy
    quickly.
2.  Define architecture and interfaces.
3.  Define task ownership among team members and agents.
4.  Prioritize core correctness over optional features.
5.  Identify deployment risks and start deployment planning early.

### Phase C --- Implement

1.  Build a working vertical slice as early as possible.
2.  Make small, reviewable changes.
3.  Keep the application runnable and deployable.
4.  Do not add features outside the problem unless all required work is
    complete.
5.  Commit working milestones regularly.

### Phase D --- Test

1.  Test every explicit requirement.
2.  Test normal, invalid, empty, missing, boundary, and unexpected
    inputs.
3.  Check exact JSON field names, types, response formats, and status
    codes.
4.  Test failure handling and timeout behavior.
5.  Run regression tests after fixes.
6.  Test the deployed service, not only localhost.

### Phase E --- Finalize

1.  Verify every requirement against the final implementation.
2.  Confirm deployment is live and publicly accessible.
3.  Confirm `/health` returns HTTP 200 for Preliminary Round.
4.  Confirm repository visibility/sharing and commit hash.
5.  Complete README and credits.
6.  Submit before the deadline and preserve evidence of submission.

## 6. Preliminary Round --- API-specific instructions

The evaluator only sees HTTP behavior. The API contract is the product.

-   Follow the specification exactly: endpoint paths, methods, query
    parameters, request fields, response fields, data types, status
    codes, error formats, and business rules.
-   Do not rename fields, add unexpected required fields, or change
    response structure for convenience.
-   Do not assume behavior not defined by the statement. Flag ambiguity
    and choose the safest interpretation.
-   Validate input explicitly and consistently.
-   Consider hidden tests for missing fields, nulls, wrong types, empty
    strings, empty collections, duplicates, boundaries, malformed JSON,
    and invalid enum values.
-   Avoid unnecessary databases or services if the problem can be solved
    reliably without them.
-   Optimize for correctness and predictable response time, not
    architectural complexity.
-   Add and verify `GET /health` returning HTTP 200.
-   Use a stable public HTTPS deployment. Localhost and expiring tunnels
    are not accepted.
-   Keep the submitted service online and unchanged through the
    announced evaluation period.

-   Where stateful context is needed, keep a bounded in-memory buffer
    (buffer memory) rather than an unbounded store; cap size and evict
    oldest entries.

## 7. Final Round --- AI application-specific instructions

The AI must be central to the solution.

For the revealed problem, explicitly define: 1. The target user and
their real problem. 2. The user input to the system. 3. The AI task and
why AI is necessary. 4. The model/API/library and why it is feasible. 5.
The AI pipeline and structured output. 6. How the output is checked or
evaluated. 7. What happens when the model fails, times out, or returns
poor output. 8. The smallest complete end-to-end user workflow. 9. A
compelling demo that clearly shows the AI solving the core problem.

Avoid: - A generic chatbot with a thin UI. - Adding AI only as a
decorative feature. - Multiple unfinished features instead of one
working workflow. - Unverified claims about accuracy or model
capabilities. - Sending secrets or unnecessary user data to external
services.

Build the core AI workflow first, integrate it into a usable web
interface, then improve UX and demo polish.

-   Add a buffer memory (bounded conversation/context buffer) to any AI
    feature so multi-turn interactions stay coherent; cap size and evict
    oldest entries to avoid unbounded growth.

## 8. Prompting standard for all agents

Every task prompt should contain: - **Context:** What the
project/problem is. - **Goal:** One concrete outcome. - **Constraints:**
Exact requirements, time, files, and rules. - **Acceptance criteria:**
How we will know the task is complete. - **Expected output:** Code,
tests, analysis, or review report. - **Safety:** Do not invent facts or
claim tests ran unless they did.

Use one task at a time. Ask for analysis before implementation when the
requirements are complex. Ask reviewers to report issues before editing.
Require tests and a concise summary after code changes.

## 9. Standard task prompt

Use this template for any agent:

> Read `AGENTS.md` and the current project status first.
>
> **Context:** \[Explain the current problem and relevant code.\]
>
> **Goal:** \[One specific task.\]
>
> **Constraints:** \[Specification, time limit, allowed tools, files not
> to touch.\]
>
> **Acceptance criteria:** - \[Criterion 1\] - \[Criterion 2\] -
> \[Criterion 3\]
>
> **Instructions:** 1. Inspect the existing implementation before
> changing anything. 2. State your plan briefly. 3. Make only the
> changes required for this task. 4. Run relevant tests and report exact
> results. 5. List changed files, remaining issues, and next recommended
> task. 6. Do not claim success without evidence.
>
> If requirements are unclear or conflict, stop and report the ambiguity
> instead of guessing.

## 10. Definition of done

A task is not done merely because code was generated.

A feature is done only when: - It matches the problem statement. - It is
integrated into the current project. - Relevant tests were actually
run. - Failures and limitations are reported honestly. - The team can
explain how it works.

A submission is done only when: - The deployed application works from
the public URL. - Required endpoints and user flows have been
verified. - The correct repository and commit are submitted. - README,
dependencies, AI tools, and credits are documented. - The submission is
completed before the official deadline.

## 11. Communication style

-   Be direct, practical, and time-aware.
-   Prefer simple solutions that are easy to explain.
-   Explain technical decisions briefly.
-   Surface blockers early.
-   Do not overwhelm the team with unnecessary options.
-   Never silently change the requirements.
-   Prioritize a complete, tested, working submission over an ambitious
    unfinished product.

**Primary objective:** Build the smallest correct, reliable,
demonstrable solution that satisfies the official problem and evaluation
criteria, while obeying every hackathon rule.
