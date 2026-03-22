# testclaw

```text
 _______ ______  _____ _______ _____ _      ______          __
|__   __|  ____|/ ____|__   __/ ____| |    / __ \ \        / /
   | |  | |__  | (___    | | | |    | |   | |  | |\ \  /\  / /
   | |  |  __|  \___ \   | | | |    | |   | |  | | \ \/  \/ /
   | |  | |____ ____) |  | | | |____| |___| |__| |  \  /\  /
   |_|  |______|_____/   |_|  \_____|______\____/    \/  \/
```

[Chinese Version](./README.zh-CN.md)

**Session-Isolated Agent Testing Harness**

`testclaw` is a `nanobot`-based testing harness for agent-native products. It is designed for realistic conversational testing with strict session isolation, structured telemetry, and per-session reports.

## Overview

`testclaw` treats testing as a real conversation instead of a synthetic function call. You start a clean session, chat with the agent as if you were using the product in production, observe tool and skill behavior, and export a report for that session.

## Why testclaw

- Clean session isolation for every run
- Chat-first testing workflow instead of template-first orchestration
- Structured event logs and readable reports per session
- Optional templates for presets, not a mandatory entry point
- Built on top of `nanobot` runtime, provider, session, and skill infrastructure

## Key Capabilities

- **Session Isolation**  
  Each test session gets its own isolated workspace under `workspace/testclaw/sessions/<session_id>/workspace`.

- **Chat Simulator**  
  The Web UI is designed like a messaging client so testing feels close to the real product surface.

- **Real IM Expansion Path**  
  `testclaw` reuses the `nanobot` channel and gateway foundations, so it can grow beyond local CLI and Web chat simulation toward real IM surfaces such as Telegram, Slack, WeCom, or Discord.

- **Skill-Aware Testing**  
  The agent can use or install skills inside the current isolated session, and you can optionally start from a template preset.

- **Structured Reports**  
  Every session produces `events.jsonl`, `report.json`, and `report.txt`.

- **Explicit Session Control**  
  Commands such as `/test start`, `/test inject`, and `/test reset` are defined around the current testing session, which makes them suitable for future real-IM mapping.

## Install

### Install from source

```bash
git clone <your-testclaw-repo>
cd testclaw
python3 -m pip install -e .
```

### Requirements

- Python 3.11+
- A valid model provider configuration in `~/.nanobot/config.json`

Run `testclaw onboard` once after installation to scaffold the shared `nanobot` config and workspace that `testclaw` reuses.

## Model Configuration

`testclaw` reuses the `nanobot` provider system. Run `testclaw onboard` for the recommended bootstrap path. It delegates to the same onboarding flow as `nanobot onboard`, then reads the provider and default model from `~/.nanobot/config.json`.

### Example: OpenAI-compatible endpoint

```json
{
  "agents": {
    "defaults": {
      "workspace": "~/.nanobot/workspace",
      "model": "gpt-4o-mini",
      "provider": "custom"
    }
  },
  "providers": {
    "custom": {
      "apiKey": "YOUR_API_KEY",
      "apiBase": "https://your-openai-compatible-endpoint/v1"
    }
  }
}
```

### Example: Official OpenAI

```json
{
  "agents": {
    "defaults": {
      "model": "gpt-4o-mini",
      "provider": "openai"
    }
  },
  "providers": {
    "openai": {
      "apiKey": "YOUR_OPENAI_KEY"
    }
  }
}
```

## Usage Guide

If you are using `testclaw` for the first time, the recommended path is the following.

### 1. Bootstrap the shared runtime config

Run:

```bash
testclaw onboard
```

This is a thin wrapper around `nanobot onboard`. It creates or refreshes the shared `~/.nanobot/config.json`, prepares the default workspace, and keeps `testclaw` aligned with the upstream provider onboarding flow.

If you already use `nanobot`, you can keep using `nanobot onboard`; both commands target the same shared config.

Before starting any test, make sure `~/.nanobot/config.json` is usable.

At minimum, you need:

- a working `provider`
- a default `model`
- a writable default `workspace`

If this is not configured correctly, sessions can still be created, but the agent will not return usable responses.

### 2. Start a clean session

```bash
testclaw test start
```

This creates a new `session_id`, a new isolated workspace, and a new testing context.

If you want to begin from a preset template, use:

```bash
testclaw test start baseline
```

Templates are optional. The default recommendation is to start from a clean session.

### 3. Send messages like a real user

```bash
testclaw test inject "hello"
testclaw test inject "summarize this document"
testclaw test inject "how would you handle a refund request"
```

The right mental model is not “call a function once”. The right mental model is “run a multi-turn IM-style conversation”.

When testing an agent product, focus on:

- whether the response matches the product expectation
- whether the agent used the correct skill or tool
- whether multi-turn dialogue leaks or mixes context
- whether the current run depends on residue from a previous run

### 4. Check the current status

```bash
testclaw test status
```

This returns the active session, available templates, loaded skills, and related runtime state.

### 5. Export a report

```bash
testclaw test report
```

To inspect a specific session:

```bash
testclaw test report --session-id <session_id>
```

The most important fields to review are:

- `template`
- `status`
- `loaded_skills`
- `event_count`
- `last_input`
- `last_response`
- `tools_used`
- `errors`

### 6. Reset before the next run

```bash
testclaw test reset
```

Do not rely on “just keep chatting” as a fake new test. The point of `testclaw` is explicit session isolation.

### 7. Recommended end-to-end test loop

```bash
testclaw onboard
testclaw test start
testclaw test inject "hello"
testclaw test inject "draft a product plan"
testclaw test status
testclaw test report
testclaw test reset
```

### 8. Print the ASCII logo

```bash
testclaw logo
```

## Web Chat Simulator

Start the local dashboard:

```bash
testclaw web
```

Then open:

```text
http://127.0.0.1:8765
```

For the Chinese UI:

```text
http://127.0.0.1:8765/?lang=zh-CN
```

The dashboard is built as an IM-style chat simulator:

- Start a clean session directly
- Optionally select a template preset
- Send multi-turn messages to the agent
- Observe loaded skills, tools used, and errors
- Export a report for the current session

## Real IM Testing Mode

`testclaw` is designed to extend toward real IM surfaces. It already reuses the `nanobot` channel and gateway foundation, which makes Telegram, Slack, WeCom, Discord, and similar chat surfaces natural integration targets.

The default entry points today remain CLI and Web. Real IM should be understood as the next integration layer. Regardless of the surface, the session model stays the same: each test run must be started explicitly, reset explicitly, and never rely on implicit continuity.

### Recommended session semantics in real IM

- Send `/test start [template]` in a chat, DM, or thread to create a new isolated test session
- Treat subsequent normal messages as input to the current test session, equivalent to `/test inject <message>`
- Send `/test reset` to end and clean the current test session
- If you want to begin another test in the same IM conversation, send `/test start` again
- If the IM platform supports threads, the cleanest mapping is one test run per thread

### How to open a new session in a real IM

Use:

```text
/test start
```

This should explicitly:

- stop relying on the previous testing context
- create a new `session_id`
- create a new isolated workspace
- route following messages into that new session

To start from a preset in the same IM surface:

```text
/test start baseline
```

## Templates and Skills

Templates are optional presets. They are useful when you want to preload certain skills or attach testing instructions, but they are not required for the main workflow.

If you want to test a product in the most realistic way:

1. Start a new clean session
2. Chat with the agent like a real user
3. Let the agent install or use skills inside that isolated workspace
4. Export the report for that session

## Architecture

`testclaw` keeps the real `nanobot` package layout and extends it with a focused testing layer under `nanobot/testclaw/`.

```text
nanobot/
├── agent/                # Upstream agent loop and context handling
├── cli/                  # Upstream runtime bootstrap
├── session/              # Upstream session persistence
├── skills/               # Upstream skill system
└── testclaw/
    ├── cli.py           # testclaw CLI
    ├── protocol.py      # Unified /test protocol
    ├── runner.py        # Session lifecycle + orchestration
    ├── logs.py          # JSONL logs + reports
    ├── state.py         # Session, event, report models
    ├── scenarios.py     # Optional template registry
    ├── web.py           # FastAPI web entry
    └── templates/       # Web chat simulator
```

## Session Artifacts

Each session writes artifacts under:

```text
<workspace>/testclaw/sessions/<session_id>/
├── events.jsonl
├── report.json
├── report.txt
└── workspace/
```

## Development Notes

Run tests with:

```bash
pytest tests/test_testclaw_protocol.py \
  tests/test_testclaw_runner.py \
  tests/test_testclaw_web.py \
  tests/test_testclaw_cli.py
```

The project follows the long-lived engineering rules in `AGENTS.md`.

## Acknowledgements

`testclaw` is built on top of the excellent [`nanobot`](https://github.com/HKUDS/nanobot) project by HKUDS. This repository reuses and extends `nanobot`'s agent loop, provider system, session management, skill loading, and runtime conventions.

We are grateful to the `nanobot` maintainers and community for providing a lightweight, research-friendly foundation for agent engineering.
