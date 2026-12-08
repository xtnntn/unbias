# Unbias（真需求挖掘与去偏提纯）

[English](README.md) | 简体中文

[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-spec%20compliant-111827)](https://agentskills.io/specification)
[![Pure Markdown](https://img.shields.io/badge/runtime-pure%20Markdown-2563eb)](#仓库结构)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

一个客户端无关、面向全领域的开放 Agent Skill：**先检验你的需求是不是真需求**，挖出未说出口的本质目标，并彻底剥离原话中夹带的预判做法、未经验证的归因猜测与 XY 问题锚定，产出一份解法中立、零偏置的「纯净需求 Prompt」，并通过原生选项一键选择**无污染子 Agent 隔离执行第一棒**或**当前主 Agent 直接执行**（无需手动复制粘贴）。

遵循开放 [Agent Skills 规范](https://agentskills.io/specification)，纯指令实现（零脚本、零运行依赖）。适用于工程研发、科研实验、工作流协同、产品决策与内容写作等任意领域，可在任何兼容 Agent Skills 的客户端中原生运行，也可直接用于任意 LLM 对话界面。

![Unbias 架构总览](assets/unbias-architecture.png)

## 效果示例：去偏前后对比

**用户原话**

> 我们每天凌晨跑的数据清洗脚本 `scripts/etl_clean.py` 越来越慢，以前 10 分钟跑完，现在要 2 个小时，经常拖到白天影响报表。我觉得肯定是 Python 的 GIL 锁死了多核并发，帮我用 Go 重写一遍，顺便接个 RabbitMQ 做异步解耦。对了清洗结果最后要写回现有的 PostgreSQL `daily_metrics` 表，表结构不能改，因为下游 BI 报表直接查它。帮我剥离需求。

**`unbias` 输出结果**

1. **真需求诊断**
   - **判定**：`🔄 需求偏移`（夹带未验证归因 + 重型预判方案）
   - **本质还原**：你字面上要求“用 Go 重写 + 上 RabbitMQ”，但真正痛点是**凌晨数据清洗耗时从 10 分钟暴涨到 2 小时、阻塞白天 BI 报表**。在尚未剖析瓶颈究竟出在 SQL、索引、逐行写入、网络 IO 还是 CPU 之前，直接跨语言重写并引入消息队列，极可能付出高昂维护成本却解决错了瓶颈。

2. **纯净需求 Prompt** *（单个可直接复制的代码块，零解法偏置）*

   ```markdown
   【核心目标】
   查明 `scripts/etl_clean.py` 每日数据清洗耗时大幅恶化的根本原因，并将其稳定提速到不影响白天业务与报表产出的水平。

   【已观察事实与输入】
   - 目标脚本：`scripts/etl_clean.py`（用户报告每日凌晨定时运行）
   - 观察现象：运行时间从过去的约 10 分钟增长到目前的约 2 小时，已开始拖延至白天并影响下游报表。

   【硬性边界】
   - 输出契约不可变更：清洗结果必须继续写入现有 PostgreSQL 的 `daily_metrics` 表，且不得修改该表结构（下游 BI 报表直接依赖）。

   【验收标准】
   - 先基于真实剖析/代码与执行证据定位耗时主因；
   - 最终方案使每日清洗稳定在凌晨窗口内完成（恢复至接近 10 分钟级别或更优），产出数据与现有口径完全一致，且运维复杂度尽可能低。

   请从第一性原理出发，先独立诊断瓶颈根因，再自主选择性价比最高、最稳健的优化方案，不必受限于任何预设技术路径。
   ```

3. **被剥离的预判做法与未验证归因清单**

   | # | 原话中的内容 | 类型 | 剥离原因（锁死了什么空间） | 转化后的本质诉求 |
   |---|---|---|---|---|
   | 1 | 肯定是 Python GIL 锁死了多核并发 | 未验证归因 | 混入事实段会直接锁死诊断方向；ETL 变慢常源于 SQL、索引、逐行写入或 IO 阻塞 | 先实证定位真正的耗时瓶颈 |
   | 2 | 用 Go 重写脚本 | 预判做法 | 跨语言重写与双栈维护成本极高，可能几行 SQL/批处理即可解决 | 显著缩短脚本运行时间 |
   | 3 | 接 RabbitMQ 做异步解耦 | 预判做法 | 为定时批处理引入常驻中间件会扩大故障面，且未证明异步队列能解决当前瓶颈 | 避免任务拖延阻塞下游报表 |

> 更多完整跨领域案例（**工程性能、工作流伪需求、科研实验、内容写作**）见 [`references/examples.md`](references/examples.md)。

## 为什么要做 Unbias？

今天的强模型在诊断根因、设计方案与权衡架构上，往往远比人类临场拍脑袋更可靠。但人类在提需求时，经常会不自觉地犯两个代价高昂的错：

1. **没说出真正想要的东西**：把临时想到的“中间手段”或“局部补丁”当成目标本身，甚至在认真优化一个本不该存在的伪需求。
2. **夹带预判方案与伪事实（XY 问题）**：把“加 Redis + 定时脚本 + 用 Go 重写”或“肯定是 GIL 锁死了”混在目标里一起喂给模型。这些词一旦进入上下文，就会触发强烈的**锚定效应（Anchoring）**，把强模型锁死在人类的次优思路里。

## 工作原理与核心机制

### 两道核心滤网

1. **第一道滤网 · 真需求检验（`Delete First` + 上溯一阶）**
   - **删除测试（Delete First）**：如果这件事完全不做，到底什么会真正坏掉？它是不是在给上游缺陷打补丁？
   - **上溯一阶（Why Behind the Why）**：如果按字面做完了，接下来会发生什么？字面诉求是终极结果，还是脑补出来的中间手段？
   - 直接给出 `✅ 真需求` / `🔄 需求偏移` / `⚠️ 疑似伪需求` 判定。若原话本身已直击本质且几乎无偏置，会诚实告知，绝不为了显摆洞察而强行挑刺。

2. **第二道滤网 · 五类对象分离与双重硬约束检验**
   - 将混在一起的表述彻底拆分为：**客观观察**、**归因猜测**、**真实硬约束**、**预判做法（HOW）**、**本质目标**，绝不把用户的猜测升级为已知事实。
   - 约束必须同时通过**不可违背检验**（合规、物理资源或外部契约红线）与**可替换性检验**（“换一种完全不同的做法达成同样结果，系统本质会变吗？”）才会保留；拿不准的一律先剥离并标注 `⚠️ 待确认是否硬约束`，随时可一键捞回。

### 防锚定与交互护栏

- **绝不夹带新私货**：剥离你的预判做法后，绝不在纯净需求、确认选项或收尾文案里偷偷塞入提纯器自己的推荐技术栈、框架或具体实现步骤。
- **粉红大象禁令**：纯净需求中绝不出现“不要用 X 方法”——提及 X 本身就会污染注意力。
- **长对话净事实蒸馏**：在多轮对话中途触发时，自动从前文提取已验证的客观事实、文件路径与实测环境限制，只隔绝旧做法与沉没成本，防止子 Agent 失忆重踩坑。
- **先提纯、后一键确认，绝不抢跑执行**：第一轮只输出诊断、纯净需求确认单与剥离清单，再通过原生交互选项（无原生工具时降级为极简数字回复）一轮收口；确认后直接沿用定稿，无需再次复制粘贴。
- **拒绝冗长盘问**：信息够用时彻底省略追问；仅在存在方向性关键盲区时，最多合并提出 **1–2 个高信息增益短问**。

### 原生选项确认与双轨执行

提纯完成后，`unbias` 优先调用宿主原生的结构化选项工具（无该工具时退化为极简 `1` / `2` / `3` 编号提示），并根据偏置严重度动态标注推荐项：

- **轨道 A · 子 Agent 隔离执行第一棒（重偏置 / 需求偏移 / 疑似伪需求时推荐）**：启动**零继承历史**的新子 Agent，**只传入**最终确认的纯净需求与必需工作区访问范围（绝不传入原话、诊断过程或剥离清单），由其独立完成最容易被锚定的根因诊断与方案定调/初版产出；完成后结果交回主会话，后续微调无缝回到主 Agent 续聊。
- **轨道 B · 当前主 Agent 直接执行（轻偏置或强依赖当前对话默契时推荐）**：跳过隔离，直接在当前会话以纯净需求为唯一基准执行认知重置并开干，保留实时互动体验。
- **暂不执行 / 自由补充**：可通过原生输入框直接补充背景或输入编号（如“把 #2 加回来”）捞回硬约束，也可保留代码块自行复制去新会话或其他模型。
- *在不支持独立子 Agent 的客户端中*：`unbias` 会自动隐去子 Agent 选项，仅提供当前会话执行与复制带去新窗口（偏置较重时优先推荐复制去新窗口）。

## 适用场景与边界

| 非常适合 | 不需要用 `unbias` |
|---|---|
| **工程与排障**：性能优化、架构重构、把未验证根因和重写方案混在一起的提问 | **明确的机械指令**：如“跑一下 `pytest -k auth`”“把版本号改成 1.2.0” |
| **工作流与协同**：怀疑自己在用复杂自动化给上游流程缺陷打补丁 | **精确的局部修改**：如“把第 42 行的 `foo` 改成 `bar`” |
| **科研与实验**：多指标权衡、实验排障中混入了拍脑袋的超参/技巧预设 | **简单事实问答**：无须提纯的常规查询与解释 |
| **写作与策略**：文章、汇报、方案被僵化模板框住，反而损害传播或说服效果 | **本身已清晰无偏置的需求**：目标、事实与硬边界已明确且未夹带预设做法 |

## 安装

### 方式一：使用开放 `skills` CLI（推荐）

适用于支持开放 [`skills`](https://github.com/vercel-labs/skills) CLI 的各类 Agent 客户端：

```bash
# 交互式安装（按需选择项目级 / 全局级与目标客户端）
npx skills add xtnntn/unbias

# 全局安装到已检测到的客户端
npx skills add xtnntn/unbias -g

# 显式指定目标客户端（示例）
npx skills add xtnntn/unbias -g -a claude-code -a codex -a cursor
```

后续可随时运行 `npx skills update` 更新。

### 方式二：手动安装（Git 克隆 / 软链多端共享）

直接克隆到所用客户端的 skills 目录；或统一克隆一份到 `~/.agents/skills/unbias`，再按需软链到各客户端目录：

```bash
git clone https://github.com/xtnntn/unbias.git ~/.agents/skills/unbias

# 各客户端 skills 目录示例：
# Claude Code
mkdir -p ~/.claude/skills && ln -s ~/.agents/skills/unbias ~/.claude/skills/unbias

# Codex
mkdir -p ~/.codex/skills && ln -s ~/.agents/skills/unbias ~/.codex/skills/unbias

# 项目级安装（适用于读取 .agents/skills/ 等项目目录的客户端）
mkdir -p .agents/skills && ln -s ~/.agents/skills/unbias .agents/skills/unbias
```

### 方式三：任意 LLM 对话界面（无需 CLI）

`unbias` 是零代码依赖的纯 Markdown Skill，你也可以直接将 [`SKILL.md`](SKILL.md) 粘贴到系统提示词、Custom Instructions、Claude Project 或 Gem 中使用，提纯后手动复制到新窗口执行即可。

## 使用方式

当你有一团还没理顺的想法、夹带了很多预判做法，或担心陷入 XY 问题时，直接用中文或英文自然触发：

- “用 `unbias` 帮我看看这是不是真需求，把我的做法剥离掉：……”
- “别被我带偏，把这段话提纯成纯净需求：……”
- *“Use `unbias` to check if this is a real need and strip my preconceived approach: ...”*
- *“Don't get anchored by my proposed fix — distill this into a clean prompt: ...”*

输出语言自动与你的输入一致，结构紧凑固定：

1. **真需求诊断**（`✅ 真需求` / `🔄 需求偏移` / `⚠️ 疑似伪需求` + 一句话本质还原）
2. **纯净需求 Prompt**（单个零偏置 Markdown 代码块，既是发车确认单，也可按需复制带走）
3. **被剥离的预判做法与未验证归因清单**（透明列出，拿不准的条目带 `⚠️` 标记便于捞回）
4. **确认与执行选择**（优先弹出宿主原生选项卡片，按需合并 1–2 个关键盲区短问；无原生工具时退化为极简 `1` / `2` / `3` 编号）：一键选择 **子 Agent 隔离执行第一棒** / **当前主 Agent 直接执行** / **暂不执行保留 Prompt**，或直接打字补充要求、写编号捞回硬约束。

## 仓库结构

```text
unbias/
├── SKILL.md                 # Skill 元信息、核心方法论与双轨执行协议
├── references/
│   └── examples.md          # 跨领域前后对比案例（按需加载）
├── assets/
│   └── unbias-architecture.png  # 使用 chalk-diagram 生成的架构总览图
├── README.md                # 英文文档
├── README.zh-CN.md          # 中文文档
├── LICENSE                  # MIT 许可证
└── .gitignore
```

仓库根目录即为标准 [Agent Skills](https://agentskills.io/specification) 包，采用渐进式披露（Progressive Disclosure）设计：客户端发现阶段仅读取 `SKILL.md` 的前置元数据（`name` + 中英双语 `description`），激活时加载核心指令，仅在需要参考案例时按需读取 `references/examples.md`。

## 灵感与致谢

`unbias` 在「零锚定与无污染隔离执行」架构之上，吸收并融合了以下开源 Agent Skills 的优秀思路：

- 五类对象分离（Observation ≠ Hypothesis ≠ Solution）：受 [`ordinary-s/falsify-the-problem`](https://github.com/ordinary-s/falsify-the-problem) 启发
- Phase 0 *Delete First* 真需求质疑框架：受 [`danyuchn/first-principles-skill`](https://github.com/danyuchn/first-principles-skill) 启发
- “换一种做法本质变不变？”可替换性过滤准则：受 [`juxt/allium`](https://github.com/juxt/allium) 启发
- README 架构总览图基于 [`xtnntn/chalk-diagram`](https://github.com/xtnntn/chalk-diagram) 生成

## License

[MIT](LICENSE)
