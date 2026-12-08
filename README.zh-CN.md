# Unbias（真需求挖掘与去偏提纯）

[English](README.md) | 简体中文

[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-111827)](https://agentskills.io/specification)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

一个跨客户端的便携式 Agent Skill：**先检验你的需求是不是真需求**、挖出未说出口的本质目标，并彻底剥离原话中夹带的预判做法、未经验证的归因猜测与 XY 问题偏置，产出一份解法中立、零锚定的「纯净需求 Prompt」（支持一键派发给**无污染干净子 Agent 隔离执行**）。

兼容 **Antigravity / Gemini**、**Claude Code**、**Codex**、**Hermes Agent** 等支持 Agent Skills 规范的客户端。

```text
人类原始口述（夹杂真实目标 + 拍脑袋做法 + 未验证归因猜测）
  ├─ 第一道滤网 · 真需求检验     Delete First + 上溯一阶
  │                              → ✅ 真需求 / 🔄 需求偏移 / ⚠️ 疑似伪需求
  ├─ 第二道滤网 · 五类对象分离   客观观察 ≠ 归因猜测 ≠ 硬边界 ≠ 预判做法 ≠ 本质目标
  ├─ 纯净产物   · 零偏置 Prompt  绝不夹带新私货 · 粉红大象禁令（绝不写“不要用 X”）
  └─ 可选收尾   · 隔离执行       启动全新上下文子 Agent，只传纯净需求，彻底消除上下文锚定
```

## 为什么要做 Unbias？

现在的强模型在设计方案、定位根因、权衡架构上，往往远比人类临场拍脑袋强得多。但人类发起会话时，几乎总会不自觉地犯两个错：

1. **没说出真正想要的东西**：把临时想到的“中间手段”或“下游补丁”当成了目标本身，甚至在认真优化一个本不该存在的伪需求。
2. **夹带垃圾决策与伪事实（XY 问题）**：在提需求时顺手把“加 Redis + 定时脚本 + 用 Go 重写”或“肯定是 Python GIL 锁死了”一起塞进上下文。这些信息一旦进入模型视野，就会产生强烈的**上下文锚定效应（Anchoring）**，把强模型锁死在人类的次优解里。

## 核心能力

- **先验真伪、挖本质（Delete First + 上溯一阶）**：先做删除测试（“完全不做会坏掉什么？”）和上溯一阶（“这是终极结果还是中间手段？”），直给 `✅ 真需求` / `🔄 需求偏移` / `⚠️ 疑似伪需求` 判定，帮你看清自己真正想解决的问题。
- **五类对象分离（反伪事实锚定）**：把「已观察事实」「未经验证的归因猜测」「真实硬边界」「预判做法」「本质目标」彻底拆开，绝不把用户的猜测升级成已知事实。
- **双重硬约束检验**：只有同时通过「不可违背检验（合规/资源/契约红线）」与「可替换性检验（换一种做法达成同样目标，系统本质变不变？）」的约束才保留；拿不准的一律标记 `⚠️ 待确认是否硬约束`，随时可一键捞回。
- **双防锚定铁律**：
  - **不夹带新私货**：剥离你的做法后，绝不偷偷塞入提纯器自己的推荐方案。
  - **粉红大象禁令**：纯净需求里绝不出现“不要用 X 方法”——提到 X 本身就会污染注意力。
- **无污染子 Agent 隔离执行（Clean-Room Execution）**：因为你最初带偏见的原话已经留在当前对话历史中，回复「隔离执行」时会启动一个**全新上下文的子 Agent**，**只传入纯净需求与必要文件路径**，严禁传入原话、诊断与剥离清单。

## 仓库结构

```text
unbias/
├── SKILL.md                 # 核心指令与无污染隔离执行协议
├── references/
│   └── examples.md          # 跨领域前后对比案例（研发性能、工作流伪需求、科研实验、内容写作）
├── README.md                # 英文文档
├── README.zh-CN.md          # 中文文档
├── LICENSE
└── .gitignore
```

仓库根目录本身就是一个标准的 Agent Skill 目录，遵循开放 [Agent Skills 规范](https://agentskills.io/specification)。

## 安装

### 使用 `npx skills` 一键安装（推荐）

```bash
npx skills add xtnntn/unbias -g -y
```

或指定客户端安装：

```bash
npx skills add xtnntn/unbias \
  -g \
  -a claude-code \
  -a codex \
  -s unbias \
  -y
```

### 手动安装（统一一份源目录 + 软链多端同步）

```bash
git clone https://github.com/xtnntn/unbias.git ~/.agents/skills/unbias

# Claude Code
mkdir -p ~/.claude/skills
ln -s ~/.agents/skills/unbias ~/.claude/skills/unbias

# Codex
mkdir -p ~/.codex/skills
ln -s ~/.agents/skills/unbias ~/.codex/skills/unbias
```

*（Antigravity / Gemini CLI 若已将 `~/.gemini/config/skills` 指向 `~/.agents/skills` 会自动发现；否则直接 clone 到 `~/.gemini/config/skills/unbias` 即可。）*

## 使用方式

当你脑子里有一团还没理顺的想法、夹带了很多实现细节、或者担心自己陷入 XY 问题时，直接自然触发：

- “用 `unbias` 帮我看看这是不是真需求，把我的做法剥离掉：……”
- “别被我带偏，把这段话提纯成纯净需求：……”
- “帮我去偏提纯一下，准备发给新窗口：……”

输出固定包含：
1. **真需求诊断**（`✅ 真需求` / `🔄 需求偏移` / `⚠️ 疑似伪需求` + 一句话本质还原）
2. **纯净需求 Prompt**（单个可直接复制的零偏置代码块）
3. **被剥离的预判做法与未验证归因清单**（透明展示，方便随时捞回确属硬约束的条目）
4. **下一步**：直接复制去新窗口 / 回复 **「隔离执行」** 启动零污染子 Agent / 纠正本质意图或加回硬约束。

## 灵感与致谢

本 Skill 在「零锚定隔离执行」架构之上，吸收并融合了以下开源 Agent Skills 的优秀机制：
- 五类对象分离（Observation ≠ Hypothesis ≠ Solution）：受 [`ordinary-s/falsify-the-problem`](https://github.com/ordinary-s/falsify-the-problem) 启发
- Phase 0 *Delete First* 真需求质疑框架：受 [`danyuchn/first-principles-skill`](https://github.com/danyuchn/first-principles-skill) 启发
- “换一种做法本质变不变？”可替换性过滤准则：受 [`juxt/allium`](https://github.com/juxt/allium) 启发

## License

[MIT](LICENSE)
