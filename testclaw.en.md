# testclaw

[Chinese Version](./testclaw.md)

## Background

`testclaw` is an agent-native testing tool built on top of `nanobot`. Its goal is to test agents through realistic conversations while keeping every run isolated from prior context.

---

## Goals

1. Provide both CLI and Web entry points.
2. Ensure every test runs in a clean context and can be explicitly reset.
3. Support dynamic skill loading, invocation, and isolation.
4. Produce structured logs and readable reports for debugging and regression review.
5. Make testing feel like a real IM conversation instead of a synthetic script invocation.

---

## Product Principles

- The default workflow is to start a clean session and chat immediately.
- Templates are optional presets, not the mandatory entry point.
- All tests must go through a unified session lifecycle.
- Skill side effects must stay inside the isolated workspace of the current session.
- Every session must be exportable as event logs and a test report.

---

## UX Goal

When users open `testclaw`, it should feel like they are testing a real chat product rather than operating an engineering console.

The ideal flow is:

1. Create a clean session.
2. Send messages like a real user.
3. Observe how the agent responds, whether it uses skills, and whether it installs or modifies capabilities inside the current session.
4. Export the report for that session.
5. Start a new session for the next test with no cross-session contamination.

---

## Architecture Direction

The recommended direction is to keep the real `nanobot` package layout and extend it with a dedicated `nanobot/testclaw/` package instead of rebuilding a parallel framework.

```text
nanobot/
├── agent/                   # upstream agent execution
├── cli/                     # upstream runtime bootstrap
├── session/                 # upstream session management
├── skills/                  # upstream skill infrastructure
└── testclaw/
    ├── cli.py              # testclaw CLI
    ├── protocol.py         # /test protocol parsing
    ├── runner.py           # session orchestration
    ├── state.py            # explicit state models
    ├── logs.py             # structured logs and reports
    ├── scenarios.py        # optional template registry
    ├── web.py              # FastAPI web entry
    └── templates/          # IM-style frontend
```

---

## Core Modules

### 1. Session Management

- Creating a test must create a new test session.
- Reset must clear history, memory, caches, and the isolated workspace.
- Reports and logs should remain after the run, but runtime contamination must not.

### 2. Test Protocol

Recommended stable protocol:

- `/test start [template]`
- `/test inject <message>`
- `/test reset`
- `/test status`
- `/test report [session_id]`

### 3. Skills and Templates

- Skills can be called inside a session, and the agent may also install skills inside the current isolated workspace.
- Templates are only used for preloading skills, attaching instructions, or defining regression presets.
- Templates must not block the primary workflow.

### 4. Logs and Reports

Each session should record at least:

- timestamp
- `session_id`
- template name if any
- input message
- agent response
- execution status
- errors
- tools used
- loaded skills

---

## Web Experience

The Web entry point should be an IM-style chat simulator, not a traditional admin console.

The page should support at least:

- Start a clean session directly
- Optional template selection
- Multi-turn message input
- Event playback in chronological order
- Display loaded skills, tool usage, and errors
- Export the current session report

---

## CLI Experience

The CLI should remain the most stable and scriptable way to validate the core testing loop.

Recommended commands:

```bash
testclaw test start
testclaw test start baseline
testclaw test inject "hello"
testclaw test status
testclaw test report
testclaw test reset
```

---

## Session Artifacts

Recommended session artifact layout:

```text
workspace/testclaw/sessions/<session_id>/
├── events.jsonl
├── report.json
├── report.txt
└── workspace/
```

---

## Delivery Order

1. Minimal CLI loop
2. Session creation, reset, and cleanup
3. Skill loading and isolation
4. Logs and reports
5. Web chat simulator

---

## Success Criteria

- A clean session can be started immediately
- No history, memory, or skill residue remains after reset
- The agent can use or install skills inside an isolated session
- Every session can export a structured report
- The Web UI feels like a real IM conversation

---

## Acknowledgement

`testclaw` is built by extending the runtime, session, provider, and skill infrastructure of [`nanobot`](https://github.com/HKUDS/nanobot).
