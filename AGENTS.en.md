# AGENTS.en.md

[Chinese Version](./AGENTS.md)

## 1. Document Scope

This document is the long-lived execution manual for the `testclaw` project, intended for future agents and developers working in this repository.

It has two purposes:

1. Turn [`testclaw.md`](/Volumes/ST7/Projects/TestClaw/testclaw.md) into stable and executable engineering constraints.
2. Preserve implementation lessons so the project does not repeat known mistakes.

If this file conflicts with [`testclaw.md`](/Volumes/ST7/Projects/TestClaw/testclaw.md):

- Product goals, scope, and architecture direction follow [`testclaw.md`](/Volumes/ST7/Projects/TestClaw/testclaw.md).
- Execution flow, engineering rules, and retrospection rules follow this file.

---

## 2. Project Goals

`testclaw` is an agent-native testing tool extended from the `nanobot` approach, focused on repeatable, observable, and reviewable testing without context contamination.

Core goals:

1. Provide CLI or Web entry points for testing.
2. Ensure every test runs in a clean context and supports explicit reset.
3. Support dynamic skill loading and optional templates.
4. Record logs and generate reports for debugging and regression review.

---

## 3. First Principles

1. **Context isolation over feature stacking**  
   No feature may break the guarantee that each test starts clean.
2. **Reproducibility over temporary convenience**  
   Every testing action should be repeatable and traceable through logs or reports.
3. **Explicit state over implicit state**  
   Sessions, history, memory, and loaded skills must be visible, resettable, and verifiable.
4. **Minimum runnable loop first**  
   Build CLI + reset + logs first, then expand Web and template features.
5. **Every iteration must leave experience behind**  
   Fixes, pitfalls, and wrong assumptions must be written back into this file.

---

## 4. Recommended Architecture

Keep the real `nanobot` package layout and extend it instead of rebuilding a parallel directory structure.

```text
nanobot/
├── channels/
├── core/
├── skills/
├── logs/
├── cli/
├── web/
```

Module responsibilities:

- `channels/`: receive external input; do not own core state
- `core/session.py`: session lifecycle management
- `core/agent.py`: agent execution adapter with clean runs
- `skills/`: template and skill orchestration
- `logs/`: structured logs and reports
- `cli/` and `web/`: entry points only, never bypass session management

---

## 5. Delivery Priority

Build in this order:

1. CLI triggering
2. Session create / reset / cleanup
3. Skill loading and template execution
4. Logs and reports
5. Web interface

Reasoning:

- CLI validates the core path faster.
- Without session isolation, no later test result is trustworthy.
- Web is an entry point, not the core capability.

---

## 6. Non-Negotiable Engineering Constraints

### 6.1 Session Isolation

All testing commands must go through the unified session layer. No entry point may call the agent directly.

Minimum requirements:

1. A new test must create a new test session.
2. `/test reset` must clear history, memory, caches, and skill residue.
3. Session state must support explicit cleanup.
4. Logs must include a unique `session_id`.

### 6.2 Command Protocol

Stabilize these commands first:

- `/test start [template]`
- `/test inject <message>`
- `/test reset`

CLI and Web must share the same semantics.

### 6.3 Logs and Reports

Structured logs and reports must include at least:

- timestamp
- `session_id`
- template name if any
- input message
- agent response
- execution status
- errors

JSON is recommended for the raw format; text is recommended for the readable format.

### 6.4 Skill Loading

Skill execution must be:

1. Enumerable
2. Isolated
3. Observable in logs

---

## 7. Execution Strategy

Agents working in this repository should:

1. Check whether the task affects sessions, state, logs, or skill loading.
2. Review the pitfall section before touching those areas.
3. Prefer the smallest closed loop instead of wide UI expansion.
4. Write back:
   - what changed
   - what broke or misled the implementation
   - how to avoid repeating it
5. If a design harms clean-context guarantees, fix the design before moving forward.

---

## 8. Definition of Done

A feature is not done just because it runs. It must satisfy:

1. A clear entry point exists.
2. It starts inside a clean session.
3. It cleans state at the end.
4. It has structured logs.
5. It has a minimum verification path.
6. This file has been updated with the relevant lessons or decisions.

---

## 9. Update Rules

Every repository update must also review these three sections:

1. `Recent Changes`
2. `Pitfalls`
3. `Decision Log`

Even when there is no new pitfall, say that explicitly.

### 9.1 When to Update

Update this file whenever you:

- add a feature
- change architecture
- fix a bug
- adjust protocol semantics
- discover a misunderstanding
- add tests or regression strategy

### 9.2 Update Format

Prefer the following structure:

```text
Date:
Change:
Impact:
Pitfall / Problem:
Root Cause:
Preventive Rule:
Verification:
```

### 9.3 Recording Standard

Every pitfall record must state:

1. the symptom
2. the root cause
3. how to avoid it earlier next time
4. how this run verified the fix

---

## 10. Recent Changes

### 2026-03-22

- Change: Added a `testclaw onboard` command as a thin wrapper over `nanobot onboard`, so `testclaw` reuses the shared provider/model onboarding flow; updated both READMEs so first-time usage is explicitly “onboard first, then start testing”.
- Impact: CLI entry points, first-run docs, model configuration guidance, reuse boundary with upstream onboarding.
- Pitfall / Problem: Re-implementing provider/config bootstrap inside `testclaw` would make it look more self-contained in the short term, but it would quickly drift from upstream provider schema, workspace initialization, and channel default injection.
- Root Cause: It is easy to confuse “independent test entry point” with “independent infrastructure bootstrap” and fail to separate test-session isolation from shared model onboarding.
- Preventive Rule: Reuse `nanobot` onboarding/config loading for provider setup and shared workspace bootstrap; `testclaw` should add only its own testing entry point, not its own provider protocol.
- Verification: Added a CLI test that confirms `testclaw onboard` delegates to `nanobot.cli.commands.onboard`, then ran `pytest tests/test_testclaw_cli.py`

### 2026-03-21

- Change: Split README, product docs, execution manual, and frontend copy into separate Chinese and English versions rather than mixed bilingual content.
- Impact: Documentation layout, frontend language rendering, language-version strategy.
- Pitfall / Problem: Mixed-language documents were complete but hard to scan and did not match the expectation of “two separate versions”.
- Root Cause: “Bilingual support” was implemented as “mixed bilingual presentation”.
- Preventive Rule: Unless mixed display is explicitly requested, multilingual support should default to separate language versions.
- Verification: Check `README.md`, `README.zh-CN.md`, `testclaw.md`, `testclaw.en.md`, `AGENTS.md`, and `AGENTS.en.md`; ensure the Web page shows one language at a time.

### 2026-03-21

- Change: Added bilingual CLI help/report/error copy and a `testclaw logo` command, and added the logo to the README.
- Impact: CLI visible output, terminal branding, README presentation.
- Pitfall / Problem: Putting a large ASCII logo directly into `--help` caused layout wrapping.
- Root Cause: CLI help panels auto-wrap long text while ASCII logos depend on fixed width.
- Preventive Rule: Prefer dedicated commands or docs for terminal branding; keep help output readable first.
- Verification: Run tests and verify `testclaw logo`.

---

## 11. Pitfalls

### PIT-001: Building the UI before session isolation

- Symptom: It is easy to implement CLI/Web interaction first and treat reset as a later patch, which makes results untrustworthy.
- Root Cause: Mistaking entry points for the core capability and ignoring clean context as the product foundation.
- Preventive Rule: Every entry point must depend on a unified session lifecycle; do not build complex interaction layers before reset/cleanup exists.
- Verification: Every test should show explicit session creation and cleanup records.

### PIT-002: Logging text without context identifiers

- Symptom: Saving only message/response makes it impossible to locate which test produced which response.
- Root Cause: Logging model too lightweight; session, template/scenario, and status were not treated as first-class fields.
- Preventive Rule: Every log must include `session_id`, template/scenario, status, and timestamp.
- Verification: Any single log entry should independently locate one test run.

### PIT-003: Skill residue across test runs

- Symptom: Skill side effects leak into the next test.
- Root Cause: Skill lifecycle was not bound tightly enough to the test session lifecycle.
- Preventive Rule: Skill loading, execution, and release must be managed as part of the session.
- Verification: Running the same flow twice should not depend on the first run.

### PIT-004: Implementation drifting away from product intent

- Symptom: Local optimizations around a technical detail slowly move the product away from the original goal.
- Root Cause: Missing middle-layer engineering constraints between product intent and implementation.
- Preventive Rule: When in doubt, return to [`testclaw.md`](/Volumes/ST7/Projects/TestClaw/testclaw.md) and revalidate the goal.
- Verification: Every large change must clearly map back to a product goal.

### PIT-005: Reusing the upstream workspace instead of isolating test workspaces

- Symptom: Shared workspace artifacts such as memory, skill copies, or cron files can contaminate future tests.
- Root Cause: Session cleanup was mistaken for full runtime isolation.
- Preventive Rule: Each test must run inside `workspace/testclaw/sessions/<session_id>/workspace`; reset deletes the isolated workspace, not the reports.
- Verification: Reset removes the isolated workspace, and the next run gets a new `session_id` and runtime directory.

### PIT-006: Copying onboarding into `testclaw`

- Symptom: If `testclaw` maintains its own provider/config bootstrap flow, the CLI, docs, and actual runtime can diverge into similar-looking but incompatible configuration paths.
- Root Cause: “Independent test entry point” was treated as a reason to duplicate shared model onboarding infrastructure.
- Preventive Rule: `testclaw` may expose its own onboarding command name, but the implementation should delegate to `nanobot onboard` or the same config/provider construction chain instead of copying schema and bootstrap logic.
- Verification: CLI test verifies that `testclaw onboard` delegates upstream; both READMEs describe it as a shared configuration entry point.

---

## 12. Decision Log

### DEC-001: CLI before Web

- Date: 2026-03-19
- Decision: Build the minimal CLI loop before the Web interface.
- Reason: CLI is the fastest way to verify isolation, protocol semantics, and logging.

### DEC-002: Structured logs before report polish

- Date: 2026-03-19
- Decision: Standardize structured logs first; polish report presentation later.
- Reason: Without structured data, debugging and regression comparison are unstable.

### DEC-003: Pitfall history is append-only

- Date: 2026-03-19
- Decision: Maintain pitfalls as append-only history.
- Reason: The team should not lose context and repeat already-solved mistakes.

### DEC-004: Extend the real `nanobot` layout

- Date: 2026-03-20
- Decision: Extend the actual `nanobot` package layout rather than rebuilding a parallel architecture.
- Reason: This keeps reuse high and fork maintenance lower.

### DEC-005: Use isolated workspaces instead of soft cleanup

- Date: 2026-03-20
- Decision: Each test session gets its own workspace; reset removes only the runtime workspace, not the reports.
- Reason: Shared workspaces create too much implicit state.

### DEC-006: Web should feel like IM, not ops console

- Date: 2026-03-21
- Decision: The Web page must present user messages, agent outputs, and system events in chronological chat form.
- Reason: `testclaw` should test agents in a product-like usage surface.

### DEC-007: `scenario` becomes an optional template

- Date: 2026-03-21
- Decision: Start clean sessions directly by default; keep `scenario` only as an optional template preset.
- Reason: Realistic chat-first testing matters more than forcing users to pre-orchestrate flows.

### DEC-008: Use `template/preset` in user-facing language

- Date: 2026-03-21
- Decision: Use `template` in user-facing CLI/Web/report/state naming; keep `scenario` only for compatibility.
- Reason: Terminology shapes usage.

### DEC-009: Keep public docs formal and acknowledge `nanobot`

- Date: 2026-03-21
- Decision: Use a more formal open-source README structure and acknowledge `nanobot` clearly.
- Reason: `testclaw` is built for agent engineering and open collaboration, and it is explicitly based on upstream infrastructure.

### DEC-010: ASCII logo belongs in its own command

- Date: 2026-03-21
- Decision: Provide `testclaw logo` for ASCII branding and keep `--help` compact.
- Reason: Large ASCII art is unstable inside auto-wrapping help panels.

### DEC-011: Use separate language versions instead of mixed bilingual copy

- Date: 2026-03-21
- Decision: README, product docs, AGENTS, and frontend copy should use separate Chinese and English versions. The page should display one language at a time with a switch entry.
- Reason: Separate language versions are easier to read, easier to maintain, and align with user expectations.

### DEC-012: `testclaw` reuses `nanobot` onboarding instead of forking model bootstrap

- Date: 2026-03-22
- Decision: `testclaw` may provide its own `onboard` entry point, but it must reuse `nanobot onboard`, `_load_runtime_config()`, and the same provider construction chain rather than defining a separate model/provider bootstrap protocol.
- Reason: `testclaw` adds test-session isolation, not a new model integration layer. Shared onboarding avoids config drift and keeps the CLI onboarding path coherent.

---

## 13. Working Template for Future Agents

Before starting a task, answer these five questions:

1. Does this task affect session isolation?
2. Does it introduce new implicit state?
3. Does it require new log fields or report fields?
4. Could it make CLI and Web semantics inconsistent?
5. What should be written back into this file when the task is done?

If question 5 cannot be answered, the task is not truly finished.
