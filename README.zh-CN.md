# testclaw

```text
 _______ ______  _____ _______ _____ _      ______          __
|__   __|  ____|/ ____|__   __/ ____| |    / __ \ \        / /
   | |  | |__  | (___    | | | |    | |   | |  | |\ \  /\  / /
   | |  |  __|  \___ \   | | | |    | |   | |  | | \ \/  \/ /
   | |  | |____ ____) |  | | | |____| |___| |__| |  \  /\  /
   |_|  |______|_____/   |_|  \_____|______\____/    \/  \/
```

[英文版](./README.md)

**会话隔离的 Agent 测试工具**

`testclaw` 是一个基于 `nanobot` 扩展出来的 Agent Native 产品测试工具，重点解决真实对话测试、会话隔离、结构化遥测与单次会话报告导出。

## 项目概览

`testclaw` 把测试定义成真实对话，而不是单次函数调用。你可以直接开启一个干净 session，像真实用户一样与 Agent 聊天，观察其工具与 Skill 行为，并在结束后导出该 session 的测试报告。

## 为什么需要 testclaw

- 每次测试都有独立上下文，避免历史污染
- 默认以真实聊天为主，而不是先做模板编排
- 每个 session 都有结构化事件日志和可读报告
- 模板只是可选预设，不再是强制入口
- 复用 `nanobot` 的 runtime、provider、session 与 skill 基础设施

## 核心能力

- **会话隔离**  
  每次测试都会创建独立 workspace，路径位于 `workspace/testclaw/sessions/<session_id>/workspace`。

- **IM 对话模拟器**  
  Web 界面按 IM 聊天流设计，更接近真实产品使用方式。

- **真实 IM 扩展能力**  
  `testclaw` 底层复用了 `nanobot` 的 channel / gateway 基础设施，因此可以从本地 CLI 和 Web 聊天模拟器继续扩展到 Telegram、Slack、企微、Discord 等真实聊天入口。

- **Skill 感知测试**  
  你可以让 Agent 在当前隔离会话里自行安装或使用 Skill，也可以从模板预设开始测试。

- **结构化报告**  
  每个 session 都会产出 `events.jsonl`、`report.json` 和 `report.txt`。

- **显式会话控制**  
  核心命令如 `/test start`、`/test inject`、`/test reset` 都围绕“当前测试 session”工作，便于后续映射到真实 IM 场景。

## 安装

### 从源码安装

```bash
git clone <your-testclaw-repo>
cd testclaw
python3 -m pip install -e .
```

### 环境要求

- Python 3.11 及以上
- 在 `~/.nanobot/config.json` 中配置可用的模型 provider

安装完成后，建议先执行一次 `testclaw onboard`，初始化 `testclaw` 复用的共享 `nanobot` 配置与 workspace。

## 模型配置

`testclaw` 直接复用 `nanobot` 的 provider 配置体系。推荐先执行 `testclaw onboard` 做初始化；它底层复用的就是 `nanobot onboard` 那套 onboarding 流程。之后只需要在 `~/.nanobot/config.json` 里配置 provider 和默认模型。

### 示例：OpenAI 兼容接口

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

### 示例：官方 OpenAI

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

## 使用指南

如果你是第一次使用，推荐按下面顺序操作。

### 1. 先初始化共享运行时配置

先执行：

```bash
testclaw onboard
```

这个命令本质上是 `nanobot onboard` 的薄封装，会创建或刷新共享的 `~/.nanobot/config.json`、准备默认 workspace，并让 `testclaw` 和上游 `nanobot` 保持同一套 provider onboarding 流程。

如果你本来就在用 `nanobot`，也可以继续直接执行 `nanobot onboard`；两者操作的是同一份共享配置。

在开始测试之前，先确认 `~/.nanobot/config.json` 可用。

最小要求是：

- 有一个可用的 `provider`
- 有一个默认 `model`
- 默认 `workspace` 可写

如果这一步没配好，session 虽然能创建，但 Agent 无法正常返回结果。

### 2. 开一个干净 session

```bash
testclaw test start
```

这条命令会创建新的 `session_id`、新的隔离 workspace，以及一轮新的测试上下文。

如果你希望从某个模板预设开始，可以这样：

```bash
testclaw test start baseline
```

但模板不是必须项。默认推荐先从干净 session 开始。

### 3. 像真实用户一样发消息

```bash
testclaw test inject "你好"
testclaw test inject "帮我总结一下这段文档"
testclaw test inject "如果我要退款，你会怎么处理"
```

这里的思路不是“调用一个函数”，而是“像真实 IM 一样做多轮对话测试”。

如果你在测的是 Agent 产品，建议重点观察：

- 回复内容是否符合产品预期
- Agent 是否调用了正确的 Skill / Tool
- 多轮对话是否出现串上下文
- 当前轮测试是否依赖了上一次残留

### 4. 查看当前状态

```bash
testclaw test status
```

这会返回当前活动 session、可用模板、已加载技能等信息。

### 5. 导出测试报告

```bash
testclaw test report
```

如果你想查看指定 session，也可以：

```bash
testclaw test report --session-id <session_id>
```

报告里重点看这些字段：

- `template`
- `status`
- `loaded_skills`
- `event_count`
- `last_input`
- `last_response`
- `tools_used`
- `errors`

### 6. 结束这轮测试并重置

```bash
testclaw test reset
```

不要依赖“继续发消息”来假装开启新测试。`testclaw` 的核心价值就是显式 session 隔离。

### 7. 最推荐的完整测试流程

```bash
testclaw onboard
testclaw test start
testclaw test inject "你好"
testclaw test inject "帮我做一个产品方案"
testclaw test status
testclaw test report
testclaw test reset
```

### 8. 输出 ASCII Logo

```bash
testclaw logo
```

## Web 聊天模拟器

启动本地 Web 测试界面：

```bash
testclaw web
```

然后打开：

```text
http://127.0.0.1:8765
```

中文页面可以直接访问：

```text
http://127.0.0.1:8765/?lang=zh-CN
```

当前前端是一个 IM 风格的聊天模拟器：

- 直接创建干净 session
- 可选使用模板预设
- 与 Agent 进行多轮对话
- 观察已加载 Skill、工具调用和错误
- 导出当前 session 的报告

## 真实 IM 测试模式

`testclaw` 也适合继续扩展到真实 IM 场景做测试。它底层复用了 `nanobot` 的 channel / gateway 基础设施，因此可以沿着 Telegram、Slack、企微、Discord 等聊天入口继续集成。

当前默认入口仍是 CLI 和 Web。真实 IM 更适合作为下一层集成方式。无论入口是什么，`testclaw` 的 session 规则都不变：每一轮测试都必须显式开始，显式重置，不能依赖隐式延续。

### 推荐的真实 IM 会话语义

- 在某个 IM chat / thread / DM 中发送 `/test start [template]`，创建一个新的隔离测试 session
- 后续普通消息默认视为当前测试 session 的输入，等价于 `/test inject <message>`
- 发送 `/test reset`，结束并清理当前测试 session
- 如果要在同一个 IM 对话里开始新一轮测试，再次发送 `/test start`
- 如果 IM 平台本身支持 thread，推荐把“一次测试 = 一个 thread”

### 在真实 IM 里如何开新的 session

直接使用：

```text
/test start
```

这条命令应当显式：

- 结束对上一轮测试上下文延续的依赖
- 创建新的 `session_id`
- 创建新的隔离 workspace
- 将后续消息路由到这个新 session

如果要从某个模板开始：

```text
/test start baseline
```

## 模板与 Skill

模板只是可选预设。它适合预装某些 Skill 或补充测试说明，但不是默认主流程的前置条件。

如果你想按最真实的方式测试产品：

1. 新建一个干净会话
2. 像真实用户一样和 Agent 对话
3. 让 Agent 在这个隔离 workspace 内自行安装或调用 Skill
4. 导出该 session 的测试报告

## 架构说明

`testclaw` 保留真实的 `nanobot` 包结构，并在 `nanobot/testclaw/` 下扩展测试专属能力。

```text
nanobot/
├── agent/                # 上游 Agent 执行与上下文
├── cli/                  # 上游运行时入口
├── session/              # 上游会话持久化
├── skills/               # 上游 Skill 系统
└── testclaw/
    ├── cli.py           # testclaw 命令行入口
    ├── protocol.py      # 统一测试协议
    ├── runner.py        # 会话生命周期与执行编排
    ├── logs.py          # JSONL 日志与报告
    ├── state.py         # 会话、事件、报告模型
    ├── scenarios.py     # 可选模板注册表
    ├── web.py           # FastAPI Web 入口
    └── templates/       # Web 聊天模拟器
```

## 会话产物

每个 session 的产物目录：

```text
<workspace>/testclaw/sessions/<session_id>/
├── events.jsonl
├── report.json
├── report.txt
└── workspace/
```

## 开发说明

执行测试：

```bash
pytest tests/test_testclaw_protocol.py \
  tests/test_testclaw_runner.py \
  tests/test_testclaw_web.py \
  tests/test_testclaw_cli.py
```

项目遵循 `AGENTS.md` 中定义的长期工程约束。

## 致谢

`testclaw` 基于 HKUDS 的优秀开源项目 [`nanobot`](https://github.com/HKUDS/nanobot) 构建，复用了并扩展其 Agent 执行循环、provider 体系、session 管理、Skill 装载与运行时约定。

感谢 `nanobot` 的维护者与社区，为 Agent 工程提供了轻量、清晰、便于研究和扩展的基础设施。
