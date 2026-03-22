# AGENTS.md

[英文版](./AGENTS.en.md)

## 1. 文档定位

本文件是 `testclaw` 项目的长期执行手册，服务于后续所有参与本仓库的 Agent / 开发者。

目标有两个：

1. 基于 [`testclaw.md`](/Volumes/ST7/Projects/TestClaw/testclaw.md) 为项目提供稳定、统一、可执行的实现约束。
2. 把项目推进过程中踩过的坑持续沉淀进来，形成“避免重复犯错”的工作记忆。

如果本文件与 [`testclaw.md`](/Volumes/ST7/Projects/TestClaw/testclaw.md) 有冲突：

- 产品目标、范围、架构方向，以 [`testclaw.md`](/Volumes/ST7/Projects/TestClaw/testclaw.md) 为准。
- 执行流程、工程规范、踩坑复盘机制，以本文件为准。

---

## 2. 项目目标

`testclaw` 是一个基于 `nanobot` 思路延展的 Agent Native 测试工具，用于在不污染上下文的前提下，对 Agent 进行可重复、可观测、可复盘的测试。

核心目标：

1. 提供 CLI 或 Web 入口发起测试。
2. 每次测试都运行在干净上下文中，支持显式重置。
3. 支持动态加载 Skill，并在需要时套用可选模板。
4. 记录日志、产出报告，方便调试和回归验证。

---

## 3. 第一原则

后续所有实现都必须优先满足以下原则：

1. **上下文隔离优先于功能堆叠**
   任何新功能都不能破坏“每次测试环境干净”的前提。
2. **可复现优先于临时可用**
   每个测试动作都应可重复执行，并能通过日志或报告回溯。
3. **显式状态优先于隐式状态**
   会话、历史、memory、Skill 装载状态都要能看见、能重置、能验证。
4. **最小可运行闭环优先**
   先完成 CLI + 会话重置 + 日志报告的最小闭环，再扩展 Web 和复杂模板能力。
5. **每次迭代都必须留下经验**
   修过的 bug、踩过的坑、错误假设，必须写入本文件，不允许只存在于聊天记录或提交信息里。

---

## 4. 当前推荐架构

基于 [`testclaw.md`](/Volumes/ST7/Projects/TestClaw/testclaw.md)，推荐保留如下模块边界：

```text
nanobot/
├── channels/
│   ├── cli_channel.py
│   ├── web_channel.py
├── core/
│   ├── session.py
│   ├── agent.py
├── skills/
│   ├── test_skills.py
├── logs/
│   ├── test_logs.py
├── cli/
│   ├── testclaw_cli.py
├── web/
│   ├── test_dashboard.py
```

模块职责固定如下：

- `channels/`: 接收外部输入，不承载核心业务状态。
- `core/session.py`: 会话生命周期管理，负责创建、重置、清理测试上下文。
- `core/agent.py`: Agent 执行适配层，必须支持无残留运行。
- `skills/`: 测试模板与 Skill 编排，不直接负责持久化状态。
- `logs/`: 测试日志、报告输出、结果结构化。
- `cli/` 与 `web/`: 仅负责交互入口与展示，不绕过核心会话机制。

---

## 5. 功能优先级

实际开发时按下面顺序推进，不要倒置：

1. CLI 触发测试
2. Session 创建 / 重置 / 清理
3. Skill 动态加载与模板执行
4. 日志记录与报告生成
5. Web 管理界面

原因：

- CLI 更容易验证核心链路。
- 如果会话隔离不先做对，后续所有测试结果都不可信。
- Web 只是入口，不应先于核心能力建设。

---

## 6. 强制工程约束

### 6.1 会话隔离

所有测试命令都必须经过统一的 session 管理层，不允许任何入口绕过它直接调用 Agent。

最低要求：

1. 启动新测试时，必须创建新的测试会话。
2. 执行 `/test reset` 或等价命令时，必须清空 history / memory / 中间缓存 / Skill 运行残留。
3. 测试完成后，必须支持显式回收会话状态。
4. 日志必须标记 `session_id` 或等价唯一标识。

### 6.2 指令协议

优先实现并稳定以下协议：

- `/test start [template]`
- `/test inject <message>`
- `/test reset`

CLI 与 Web 的协议语义必须一致，不能一个支持软重置、另一个支持硬重置而不说明。

### 6.3 日志与报告

日志和报告必须结构化，至少包含：

- 时间戳
- `session_id`
- 模板名（如有）
- 输入消息
- Agent 响应
- 执行状态
- 错误信息

推荐 JSON 作为底层格式，文本报告作为可读视图。

### 6.4 Skill 装载

Skill 的测试执行必须满足：

1. 可枚举：知道当前加载了哪些 Skill。
2. 可隔离：单次测试结束后不会把 Skill 状态泄漏到下一次测试。
3. 可观测：日志中可看到调用了哪个 Skill。

---

## 7. 实施策略

后续 Agent 在执行任务时，默认遵守下面的工作方式：

1. 先确认本次改动是否触碰会话、状态、日志、Skill 装载。
2. 如果触碰上述任一项，必须先检查本文件的“踩坑记录”。
3. 改动优先做最小闭环，不一次性扩展过多界面层逻辑。
4. 每次完成后，补充：
   - 本次做了什么
   - 遇到了什么坑
   - 如何避免再次发生
5. 如果发现当前设计会破坏“干净上下文”，优先修正设计，不要为了赶进度绕过。

---

## 8. 完成定义

一个功能不能因为“能跑”就算完成，至少要满足：

1. 存在明确入口，例如 CLI 命令或 Web 操作。
2. 能在干净会话中启动。
3. 能在结束后清理状态。
4. 有结构化日志可追踪。
5. 有最小验证方式，能证明没有明显回归。
6. 本文件已更新对应经验或约束。

---

## 9. 更新规则

本节是硬规则。以后每次更新仓库时，都必须同步更新本文件，至少检查下面 3 个区块：

1. `最近变更`
2. `踩坑记录`
3. `决策记录`

如果本次修改没有新增坑，也要明确写“本次未新增新坑”。

### 9.1 更新时机

以下任一情况发生时，必须更新本文件：

- 新增功能
- 修改架构
- 修复 bug
- 调整命令协议
- 发现之前理解有误
- 补充测试或回归策略

### 9.2 更新格式

每次更新优先采用下面格式追加，不要只改一句模糊描述：

```text
日期:
变更:
影响范围:
踩坑/问题:
根因:
预防规则:
验证方式:
```

### 9.3 记录标准

“踩坑记录”必须写清楚 4 件事：

1. 现象是什么
2. 根因是什么
3. 下次如何在编码前避免
4. 本次如何验证问题确实消失

如果缺少其中任意一项，这条记录视为无效。

---

## 10. 最近变更

### 2026-03-22

- 变更: 新增 `testclaw onboard` 命令，作为 `nanobot onboard` 的薄封装复用共享模型/provider onboarding；同时更新 README 中英文版，把首次使用路径明确为“先 onboard，再 start test”
- 影响范围: CLI 入口、首次使用路径、README 模型配置说明、上游 onboarding 复用边界
- 踩坑/问题: 如果在 `testclaw` 内再复制一套 provider/config 初始化逻辑，短期看起来更独立，但很容易和上游 `nanobot` 的 provider schema、workspace 初始化、channel 默认配置注入逐步漂移
- 根因: 容易把“测试产品需要独立入口”误解成“连基础 onboarding 也要分叉实现”，没有把“测试会话隔离”和“共享模型接入配置”区分成两层职责
- 预防规则: 以后凡是模型接入、provider 配置、默认 workspace 初始化这类基础设施能力，优先复用 `nanobot` 的 onboarding / config 加载逻辑；`testclaw` 只补自己的测试会话入口，不复制上游配置协议
- 验证方式: 新增 CLI 测试确认 `testclaw onboard` 会委托到 `nanobot.cli.commands.onboard`，并通过 `pytest tests/test_testclaw_cli.py`

- 变更: 将 README 中英文版重排为更像对外项目首页的结构，按“概览 -> 为什么需要 -> 核心能力 -> 安装/配置 -> 使用指南 -> Web -> 真实 IM -> 架构/产物 -> 致谢”的顺序组织；同时新增 `.gitignore`，忽略 `.playwright-cli`、`.pytest_cache` 与 `__pycache__`
- 影响范围: README 对外展示结构、仓库提交内容、git 清洁度
- 踩坑/问题: 如果 README 保持“边实现边堆内容”的顺序，虽然信息齐全，但首页不够像正式项目；如果没有 `.gitignore`，测试缓存和截图目录会被误加入仓库
- 根因: 之前的 README 是在迭代过程中逐段追加形成的，没有再做一次首页视角的结构整理；仓库也缺少基本忽略规则
- 预防规则: 对外 README 需要定期按“首页阅读路径”重排，而不是只追加内容；新仓库在准备首次推送前必须先补 `.gitignore`
- 验证方式: 手工检查 `README.md` 与 `README.zh-CN.md` 的主顺序已统一收敛，`git status` 不再包含缓存目录，并重新通过 `pytest tests/test_testclaw_protocol.py tests/test_testclaw_runner.py tests/test_testclaw_web.py tests/test_testclaw_cli.py`

### 2026-03-21

- 变更: 移除 README 中与“使用指南”重复的 `Quick Start` 区块，把必要命令收拢到统一的操作流里，避免首页出现两套近似说明
- 影响范围: README 信息架构、首页可读性、对外展示简洁度
- 踩坑/问题: 如果 `Quick Start` 和 `使用指南` 同时存在，且两者内容高度重复，README 会显得啰嗦，用户也不清楚应该看哪一块
- 根因: 早期 README 先有命令式概览，后面又补了完整操作流，但没有及时合并结构
- 预防规则: README 中同一层级的“怎么用”说明只能保留一套主路径；如果已经有完整使用指南，就不要再平行保留重复的 Quick Start
- 验证方式: 手工检查 `README.md` 与 `README.zh-CN.md` 已移除 `Quick Start` 区块，核心命令仍保留在 `Usage Guide / 使用指南` 中

### 2026-03-21

- 变更: 将“现在怎么用 testclaw 测试”的实际操作流整合进 README 中英文版，补充了从模型配置、创建 session、发送消息、查看状态、导出报告到 reset 的完整使用指南
- 影响范围: README 对外使用说明、上手路径、产品展示完整度
- 踩坑/问题: 如果 README 只有能力描述和命令示例，没有按真实使用顺序给出完整测试闭环，新用户很难快速理解“到底该先做什么、后做什么”
- 根因: 之前的 README 更偏功能说明，而不是按用户视角组织的操作指南
- 预防规则: 对外 README 除了讲“是什么”，还必须讲“怎么用”，并且使用说明应按实际操作顺序组织
- 验证方式: 手工检查 `README.md` 与 `README.zh-CN.md` 已包含完整 Usage Guide / 使用指南，并重新通过 `pytest tests/test_testclaw_protocol.py tests/test_testclaw_runner.py tests/test_testclaw_web.py tests/test_testclaw_cli.py`

### 2026-03-21

- 变更: 清理 README 中偏“写给文档作者”的元描述，把真实 IM 相关内容改成直接面向用户的产品说明
- 影响范围: README 对外展示口径、真实 IM 能力描述方式
- 踩坑/问题: README 如果出现“推荐文档口径”这类元话术，会让首页看起来像内部草稿，而不是对外项目说明
- 根因: 在补充能力说明时，把写作过程中的思考残留到了最终文档里
- 预防规则: README 必须始终面向外部用户和贡献者；任何“如何写文档”的提示都只能留在内部手册，不能进入对外首页
- 验证方式: 手工检查 `README.md` 与 `README.zh-CN.md` 已移除元描述，只保留面向用户的能力说明

### 2026-03-21

- 变更: 在 README 中补充“真实 IM 测试模式”说明，明确 `testclaw` 可以沿 `nanobot` 的 channel / gateway 基础设施扩展到真实 IM，但当前默认入口仍是 CLI 与 Web；同时补充了在真实 IM 里通过 `/test start` 显式创建新 session 的推荐语义
- 影响范围: README 产品能力描述、真实 IM 接入说明、session 语义文档化
- 踩坑/问题: 如果只强调 Web 聊天模拟器，而不解释真实 IM 扩展路径与 session 规则，用户容易误以为 `testclaw` 只能在本地测试，或者在真实 IM 里依赖隐式上下文继续测试
- 根因: 之前的文档更偏当前已实现入口，没有把“未来真实 IM 集成也必须遵守显式 session 边界”讲清楚
- 预防规则: 以后凡是文档描述入口能力，都要同时说明“当前默认入口”和“可扩展入口”的边界，并明确新 session 的创建方式
- 验证方式: 手工检查 `README.md` 与 `README.zh-CN.md` 已包含真实 IM 测试模式与 `/test start` 开新 session 的说明，并重新通过 `pytest tests/test_testclaw_protocol.py tests/test_testclaw_runner.py tests/test_testclaw_web.py tests/test_testclaw_cli.py`

### 2026-03-21

- 变更: 将 README、`testclaw.md`、`AGENTS.md` 与前端文案改为中英文分离版本，不再在同一份文档或页面中混排两种语言；新增 `README.zh-CN.md`、`testclaw.en.md`、`AGENTS.en.md`
- 影响范围: 对外文档组织方式、前端语言呈现方式、项目语言版本策略
- 踩坑/问题: 把两种语言直接混排在同一份文档和同一块 UI 文案里，虽然信息完整，但阅读节奏差，扫描成本高，也不符合“独立语言版本”的使用预期
- 根因: 之前把“双语支持”误实现成了“双语混排”，没有区分“支持两种语言”和“同屏展示两种语言”
- 预防规则: 以后凡是做多语言支持，默认先判断是“独立语言版本”还是“混排展示”；如果没有明确要求混排，一律采用分离版本
- 验证方式: 手工检查 `README.md`、`README.zh-CN.md`、`testclaw.md`、`testclaw.en.md`、`AGENTS.md`、`AGENTS.en.md` 为单语言文件；检查 Web 首页同一时刻只显示一种语言；并重新通过 `pytest tests/test_testclaw_protocol.py tests/test_testclaw_runner.py tests/test_testclaw_web.py tests/test_testclaw_cli.py`

### 2026-03-21

- 变更: 将 CLI 帮助、报告文本和常见错误提示补为中英双语，并新增 `testclaw logo` 命令输出 ASCII 风格的 `TESTCLAW` logo；README 顶部同步加入 logo
- 影响范围: CLI 可见输出、README 品牌展示、终端使用体验
- 踩坑/问题: 直接把大块 ASCII logo 塞进 `--help` 会被终端宽度折行，视觉效果不稳定，反而损伤可读性
- 根因: CLI 帮助面板会对长文本做自动换行，而 ASCII logo 对布局宽度非常敏感
- 预防规则: 以后终端品牌元素优先通过独立命令或文档展示，不要默认嵌入帮助面板主体；帮助页以稳定可读为第一优先级
- 验证方式: 通过 `pytest tests/test_testclaw_protocol.py tests/test_testclaw_runner.py tests/test_testclaw_web.py tests/test_testclaw_cli.py`，并手工验证 `testclaw logo` 的输出

### 2026-03-21

- 变更: 将 README、`testclaw.md`、`AGENTS.md` 的主内容与 Web 前端用户可见文案统一改为中英双语，并正式补充对 `nanobot` 的致谢
- 影响范围: 项目对外文档、Web 页面文案、产品介绍口径、开源说明
- 踩坑/问题: 如果 README、产品文档和页面文案只在单一语言上完整，跨语言协作时很容易出现理解断层；同时如果缺少对上游项目的明确致谢，也不利于开源上下文的传承
- 根因: 早期实现优先推进功能闭环，文档和产品语言层还没有被系统整理
- 预防规则: 以后凡是用户可见的重要文档和界面文案，都要优先保持中英双语；凡是显著复用上游基础设施，都要在 README 中明确致谢来源
- 验证方式: 手工检查 README、`testclaw.md`、`AGENTS.md` 与 Web 首页关键文案均为双语，并重新通过 `pytest tests/test_testclaw_protocol.py tests/test_testclaw_runner.py tests/test_testclaw_web.py tests/test_testclaw_cli.py`

### 2026-03-21

- 变更: 将对外术语从 `scenario` 收口为 `template/preset`，CLI、Web、JSON 输出与报告优先使用 `template` 字段；内部保留兼容别名，避免打断已有实现
- 影响范围: CLI 文案、Web 页面文案、状态/事件/报告 JSON、README、`testclaw.md`
- 踩坑/问题: 即使默认流程已经不再强依赖 `scenario`，只要对外字段和文案还继续暴露旧概念，使用者仍会误以为“先编排场景”才是主工作流
- 根因: 之前只改了流程，没有彻底改产品语言，导致实现语义和用户心智模型继续错位
- 预防规则: 以后凡是用户可见的命名，必须优先反映真实主流程；如果某个概念只剩兼容作用，就不能继续占据主字段和主文案
- 验证方式: 更新 `tests/test_testclaw_protocol.py`、`tests/test_testclaw_runner.py`、`tests/test_testclaw_cli.py`，并重新通过 `pytest tests/test_testclaw_protocol.py tests/test_testclaw_runner.py tests/test_testclaw_web.py tests/test_testclaw_cli.py`

### 2026-03-21

- 变更: 将 `scenario` 从测试必选入口降为可选模板，`/test start` 与 Web 的 `New Session` 默认可直接创建干净会话，不再要求先选场景
- 影响范围: CLI 协议、Web 入口、会话状态模型、报告展示文案、前端主流程
- 踩坑/问题: 如果把 `scenario` 设计成必填，用户会被迫先做测试编排，无法像真实产品那样直接开一个新对话测试 Agent，自安装 skill 的主路径也会被扭曲
- 根因: 早期实现过度偏向“可重复回归测试”的工程视角，没有把“探索式真实对话测试”作为默认工作流
- 预防规则: 以后凡是影响入口流程的设计，都默认先满足 ad hoc session；模板、scenario、预装 skill 只能作为附加能力，不能卡在主路径前面
- 验证方式: 更新 `tests/test_testclaw_protocol.py`、`tests/test_testclaw_runner.py`、`tests/test_testclaw_web.py`、`tests/test_testclaw_cli.py`，并重新通过 `pytest tests/test_testclaw_protocol.py tests/test_testclaw_runner.py tests/test_testclaw_web.py tests/test_testclaw_cli.py`

### 2026-03-21

- 变更: 将 Web 入口从控制面板式页面改为 IM 对话模拟器，新增会话事件流接口 `/api/test/events/{session_id}`，前端按用户消息 / Agent 响应 / 系统事件渲染聊天气泡
- 影响范围: Web 展示层、Web API、对话事件回放方式、前端交互模型
- 踩坑/问题: 只展示最后一条 response 和原始 report 虽然便于调试，但无法模拟真实 IM 场景，测试者也看不到多轮对话上下文，导致“像产品一样测产品”的目标落空
- 根因: 第一版 Web 更偏工程控制台视角，没有把“测试过程应尽量接近真实用户聊天界面”作为前端第一原则
- 预防规则: 后续所有 Web/前端迭代都优先从真实对话场景出发设计交互；如果一个页面不能按时间顺序回放完整会话，就不算满足测试入口要求
- 验证方式: 更新 `tests/test_testclaw_web.py` 覆盖事件接口与页面渲染，并重新通过 `pytest tests/test_testclaw_web.py tests/test_testclaw_runner.py tests/test_testclaw_cli.py tests/test_testclaw_protocol.py`

### 2026-03-20

- 变更: 引入 `nanobot` 工程基线，新增 `nanobot/testclaw/` 子包，落地 `testclaw` CLI、会话控制、结构化日志、报告生成与 FastAPI Web 后台
- 影响范围: CLI 协议、会话隔离实现、Skill 装载方式、日志/报告目录、Web 管理入口、测试基线
- 踩坑/问题: 上游 `ContextBuilder.build_system_prompt()` 虽然接收 `skill_names`，但默认实现没有真正把显式场景 Skill 注入系统提示，导致“声明式装载 Skill”看起来存在、实际不生效
- 根因: 直接复用上游 Agent 上下文拼装时，没有先核对 `skill_names` 参数在真实调用链中是否被消费
- 预防规则: 以后凡是复用上游扩展点，不能只看函数签名，必须沿调用链检查参数是否真正参与最终上下文或状态变更
- 验证方式: 新增 `test_testclaw_runner.py`、`test_testclaw_web.py`、`test_testclaw_cli.py`、`test_testclaw_protocol.py`，并通过 `pytest tests/test_testclaw_protocol.py tests/test_testclaw_runner.py tests/test_testclaw_web.py tests/test_testclaw_cli.py`

### 2026-03-19

- 变更: 初始化 `AGENTS.md`
- 影响范围: 项目执行规范、实施顺序、经验沉淀机制
- 踩坑/问题: 当前仓库只有需求文档，没有真实代码结构，容易在后续开发时直接跳进实现，导致架构与目标脱节
- 根因: 缺少统一的 Agent 执行手册与复盘约束
- 预防规则: 后续任何实现前，先对照本文件确认模块边界、优先级和完成定义
- 验证方式: 未来每次提交或主要修改时，同步检查本文件是否已更新

---

## 11. 踩坑记录

本区块必须持续追加，只增不删；如果旧规则失效，只能标注“已废弃 + 原因”，不能直接抹掉历史。

### PIT-001: 先做界面、后补会话隔离

- 日期: 2026-03-19
- 现象: 容易先实现 CLI/Web 交互，再把会话重置当成后补能力，最终导致测试结果不可信
- 根因: 把入口层误当成核心能力，忽略了“干净上下文”才是产品成立基础
- 预防规则: 所有入口开发都必须依赖统一 session 生命周期；没有 reset/cleanup 能力前，不推进复杂交互层
- 验证方式: 每个测试启动前后都能看到明确的会话创建和清理记录

### PIT-002: 日志只记录文本，不记录上下文标识

- 日期: 2026-03-19
- 现象: 只保存 message/response 时，无法判断响应属于哪次测试，也无法排查串话和污染
- 根因: 日志模型设计过于轻量，没有把 session、scenario、status 当成一等字段
- 预防规则: 任何日志结构都必须包含 `session_id`、场景名、状态、时间戳
- 验证方式: 随机抽取一条日志，必须能独立定位到一次完整测试

### PIT-003: Skill 执行后残留状态

- 日期: 2026-03-19
- 现象: 某次 Skill 对 Agent memory 或中间缓存产生副作用，影响下一次测试
- 根因: Skill 生命周期与测试会话生命周期没有强绑定
- 预防规则: Skill 装载、执行、释放都纳入测试会话管理；默认假设 Skill 是有副作用的
- 验证方式: 连续执行相同场景两次，第二次结果不依赖第一次运行残留

### PIT-004: 需求文档与实现偏离

- 日期: 2026-03-19
- 现象: 开发过程中容易围绕某个技术点局部优化，最后偏离 `testclaw` 的核心目标
- 根因: 缺少把产品目标翻译成工程约束的中间层文档
- 预防规则: 有歧义时回到 [`testclaw.md`](/Volumes/ST7/Projects/TestClaw/testclaw.md) 校验目标，再按本文件执行
- 验证方式: 每次较大改动都能说明它对应的是哪个产品目标

### PIT-005: 只复用上游 workspace，不做测试级隔离

- 日期: 2026-03-20
- 现象: 如果直接把测试流量打到共享 `workspace`，即使 `SessionManager` 清空 history，仍然可能残留 memory、skill 副本、cron 文件或其他运行痕迹，导致跨测试污染
- 根因: 把“会话清理”误当成“运行时全隔离”；实际上上游 `nanobot` 的 memory、skills、sessions 都依赖 workspace 目录
- 预防规则: `testclaw` 每次测试必须创建独立 `workspace/testclaw/sessions/<session_id>/workspace`，Agent 只在该目录内运行；报告与事件日志放在会话根目录，reset 时销毁隔离 workspace
- 验证方式: 通过 `test_start_inject_reset_creates_isolated_runtime` 验证 reset 后隔离 workspace 被删除，重新 start 时生成新的 `session_id` 与新的工作目录

### PIT-006: 为 `testclaw` 单独复制一套 onboarding

- 日期: 2026-03-22
- 现象: 如果在 `testclaw` 里自己维护一套 provider/config 初始化流程，README、CLI 和真实运行时可能很快出现“入口写法一样、实际配置协议不同”的分叉
- 根因: 没有把“测试入口独立”与“模型接入基础设施共享”分层处理，误把复用上游当成体验不完整
- 预防规则: `testclaw` 可以提供自己的 onboarding 命令名，但实现必须优先委托上游 `nanobot onboard` 或同一套 config/provider 构造函数，不能复制 schema 和初始化逻辑
- 验证方式: 通过 CLI 测试验证 `testclaw onboard` 委托到上游 onboarding；手工检查 README 中英文版都把它说明为共享配置入口

---

## 12. 决策记录

### DEC-001: 先 CLI，后 Web

- 日期: 2026-03-19
- 决策: 优先建设 CLI 最小可运行链路，再扩展 Web 管理界面
- 原因: CLI 更利于验证会话隔离、指令协议和日志闭环

### DEC-002: 先做结构化日志，再做展示层报告优化

- 日期: 2026-03-19
- 决策: 底层统一输出结构化日志，报告展示可以后置
- 原因: 没有结构化数据，就无法稳定做调试、回归、比对和 UI 展示

### DEC-003: 踩坑记录只增不删

- 日期: 2026-03-19
- 决策: 经验库采用追加式维护，历史错误不直接删除
- 原因: 防止团队失去上下文，重复掉进已经验证过的坑

### DEC-004: 基于真实 `nanobot` 包布局扩展，而不是重写文档示意目录

- 日期: 2026-03-20
- 决策: 保留上游 `nanobot/cli`、`nanobot/session`、`nanobot/agent` 等真实结构，在其上新增 `nanobot/testclaw/`，而不是再平行造一套同职责目录
- 原因: 这样更容易复用上游 CLI、Provider、AgentLoop、SkillsLoader 与 SessionManager，降低 fork 维护成本

### DEC-005: 用“隔离 workspace”保证测试干净，而不是在共享 workspace 上做软清理

- 日期: 2026-03-20
- 决策: 每个测试会话使用独立子 workspace，日志与报告写入 `workspace/testclaw/sessions/<session_id>/`，reset 时只销毁隔离运行目录，不删除报告产物
- 原因: 共享 workspace 的 memory / skills / sessions / cron 都可能形成隐式状态；隔离 workspace 更符合 `testclaw` 的第一原则，也更利于复盘

### DEC-006: Web 页面优先模拟 IM 对话，而不是做纯运维控制台

- 日期: 2026-03-21
- 决策: Web 主界面采用聊天流布局，必须能按时间顺序展示用户输入、Agent 输出和系统事件；报告和技能状态退到侧栏做遥测辅助
- 原因: `testclaw` 的核心价值是“在接近真实产品使用方式的前提下测试 Agent”，因此前端首先应该像 IM，而不是像后台管理页

### DEC-007: `scenario` 只保留为可选模板，默认工作流改为 ad hoc session

- 日期: 2026-03-21
- 决策: `testclaw` 的默认入口是直接新建干净 session；`scenario` 继续保留，但只作为可选模板，用于预装 skill 或回归测试预设
- 原因: 真实产品测试首先应该支持“直接开聊并观察 Agent 行为”，而不是强迫用户先做测试编排；否则会削弱探索式测试和 skill 自安装场景

### DEC-008: 对外产品语言统一用 `template/preset`，不再把 `scenario` 暴露为主概念

- 日期: 2026-03-21
- 决策: 用户可见的 CLI 参数、Web 文案、状态字段、报告字段统一以 `template` 表达可选预设；`scenario` 只在内部兼容层和历史记录中保留
- 原因: 术语会塑造使用方式；既然默认路径已经是直接开聊，就不应继续让旧概念占据用户心智入口

### DEC-009: 对外文档与主界面采用中英双语，README 正式化并显式致谢 `nanobot`

- 日期: 2026-03-21
- 决策: README、产品说明和主界面文案默认采用中英双语；README 采用更正式的开源项目结构，并在显著位置致谢 `nanobot`
- 原因: `testclaw` 面向 Agent 工程与开源协作，双语文档更利于传播与协作；同时项目基于 `nanobot` 扩展，必须明确承认上游贡献

### DEC-010: ASCII logo 通过独立 CLI 命令输出，不嵌入默认帮助主面板

- 日期: 2026-03-21
- 决策: 提供 `testclaw logo` 输出 ASCII logo，并在 README 顶部展示；默认 `--help` 保持简洁，不直接承载大块 ASCII 图形
- 原因: 大块 ASCII 图形在帮助面板里容易因终端宽度被折行，破坏可读性

### DEC-011: 多语言内容采用独立语言版本，不做中英混排

- 日期: 2026-03-21
- 决策: README、产品文档、执行手册和前端文案默认采用中英文分离版本；页面在同一时刻只展示一种语言，并提供切换入口
- 原因: 分离版本比混排版本更利于阅读、扫描和后续维护，也更符合用户对“中英文两版”的预期

### DEC-012: `testclaw` 复用 `nanobot` onboarding，不分叉模型接入配置

- 日期: 2026-03-22
- 决策: `testclaw` 可以提供自己的 `onboard` 入口，但底层必须复用 `nanobot onboard`、`_load_runtime_config()` 与 provider 构造链路，不再维护独立的模型/provider 初始化协议
- 原因: `testclaw` 的核心增量是测试会话隔离，不是重新定义模型接入；共享 onboarding 可以避免配置协议漂移，也让 CLI 文档路径更统一

---

## 13. 后续 Agent 执行模板

每次开始任务前，先回答下面 5 个问题：

1. 本次改动是否影响会话隔离？
2. 本次改动是否引入新的隐式状态？
3. 本次改动是否需要新日志字段或报告字段？
4. 本次改动是否可能让 CLI / Web 协议不一致？
5. 本次任务结束后，应该把什么经验写回本文件？

如果第 5 个问题回答不出来，说明这次工作还没有真正完成复盘。
