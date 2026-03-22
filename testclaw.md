# testclaw

[英文版](./testclaw.en.md)

## 背景

`testclaw` 是一个基于 `nanobot` 延展出来的 Agent Native 产品测试工具，目标是在不污染上下文的前提下，用尽量接近真实产品使用方式的对话去测试 Agent。

---

## 目标

1. 提供 CLI 和 Web 两种测试入口。
2. 确保每次测试都运行在干净上下文中，并支持显式重置。
3. 支持 Skill 的动态加载、调用与隔离。
4. 产出结构化日志和可读报告，方便调试、回归和复盘。
5. 让测试流程尽量接近真实 IM 对话，而不是抽象脚本调用。

---

## 产品原则

- 默认工作流是直接新建一个干净 session，然后开始聊天。
- 模板只是可选预设，不是强制入口。
- 所有测试都必须经过统一的 session 生命周期管理。
- Skill 的副作用必须被限制在当前 session 的隔离 workspace 内。
- 每个 session 都必须能导出事件日志和测试报告。

---

## 用户体验目标

用户打开 `testclaw` 后，应该感觉自己在测试一个真实的聊天产品，而不是操作一个工程控制台。

理想流程如下：

1. 新建一个干净 session。
2. 像真实用户一样发送消息。
3. 观察 Agent 如何响应、是否调用 Skill、是否在当前 session 中安装或修改能力。
4. 导出本次 session 的报告。
5. 如需测试新的内容，直接开下一个 session，互不污染。

---

## 架构方向

推荐保留 `nanobot` 的真实包结构，在其上增加 `nanobot/testclaw/` 子包，而不是重新造一套平行目录。

```text
nanobot/
├── agent/                   # 上游 Agent 执行逻辑
├── cli/                     # 上游运行时入口
├── session/                 # 上游 session 管理
├── skills/                  # 上游 skill 基础设施
└── testclaw/
    ├── cli.py              # testclaw CLI
    ├── protocol.py         # /test 协议解析
    ├── runner.py           # 会话编排与测试执行
    ├── state.py            # 显式状态模型
    ├── logs.py             # 结构化日志与报告
    ├── scenarios.py        # 可选模板注册表
    ├── web.py              # FastAPI Web 入口
    └── templates/          # IM 风格前端
```

---

## 核心模块

### 1. 会话管理

- 新建测试时必须创建新的测试会话。
- reset 时必须清空 history、memory、缓存和隔离 workspace。
- 测试完成后应保留日志和报告，但不保留运行污染。

### 2. 指令协议

推荐稳定以下协议：

- `/test start [template]`
- `/test inject <message>`
- `/test reset`
- `/test status`
- `/test report [session_id]`

### 3. Skill 与模板

- Skill 可以在会话中被调用，也可以由 Agent 在当前隔离 workspace 中安装。
- 模板只用于预装 Skill、附加说明或回归测试预设。
- 模板不应卡住主流程。

### 4. 日志与报告

每个 session 至少应记录：

- 时间戳
- `session_id`
- 模板名（如有）
- 输入消息
- Agent 响应
- 执行状态
- 错误信息
- 调用过的 tools
- 已加载的 skills

---

## Web 形态

Web 入口应当是 IM 风格的聊天模拟器，而不是传统后台控制台。

页面需要至少具备：

- 直接新建干净 session
- 可选模板选择
- 多轮消息输入
- 按时间顺序回放事件流
- 显示已加载 Skill、工具调用和错误
- 导出当前 session 报告

---

## CLI 形态

CLI 应作为最容易验证核心链路的入口，优先保证稳定和可脚本化。

推荐命令：

```bash
testclaw test start
testclaw test start baseline
testclaw test inject "hello"
testclaw test status
testclaw test report
testclaw test reset
```

---

## 数据产物

建议每个 session 的产物目录如下：

```text
workspace/testclaw/sessions/<session_id>/
├── events.jsonl
├── report.json
├── report.txt
└── workspace/
```

---

## 开发顺序

1. CLI 最小闭环
2. Session 创建、重置、清理
3. Skill 装载与隔离
4. 日志和报告
5. Web 聊天模拟器

---

## 成功标准

- 能直接新建一个干净 session 并开始测试
- reset 后没有 history / memory / skill 残留
- Agent 可在隔离会话中使用或安装 Skill
- 每个 session 都能导出结构化报告
- Web 前端看起来像真实 IM 对话

---

## 致谢

`testclaw` 基于 [`nanobot`](https://github.com/HKUDS/nanobot) 的运行时、session、provider 与 skill 基础设施扩展实现。
