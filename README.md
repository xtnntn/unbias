# Unbias

English | [简体中文](README.zh-CN.md)

[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-111827)](https://agentskills.io/specification)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A portable Agent Skill that **tests whether your ask is a real requirement**, excavates the unspoken underlying goal, and strips away premature solutions, unverified causal guesses, and XY-problem anchoring — producing a clean, solution-agnostic prompt for frontier models (with optional zero-pollution subagent execution).

Designed for skills-compatible clients including **Antigravity / Gemini**, **Claude Code**, **Codex**, and **Hermes Agent**.

```text
Raw Human Ask (mixed goal + half-baked solution + guessed root cause)
  ├─ Filter 1 · Reality Check     Delete First + Why Behind the Why
  │                               → ✅ Real Need / 🔄 Shifted Goal / ⚠️ Suspected Pseudo-Need
  ├─ Filter 2 · 5-Object Split    Observation ≠ Hypothesis ≠ Hard Constraint ≠ Smuggled HOW ≠ True Outcome
  ├─ Output   · Pure Prompt       Zero solution smuggling · Zero "pink elephant" negative anchoring
  └─ Optional · Clean-Room Run    Fresh isolated subagent fed ONLY the distilled prompt (zero raw-context bias)
```

## Why Unbias?

Frontier models are often far better at designing solutions than humans are at improvising them mid-sentence. Yet when people prompt an AI, they routinely make two costly mistakes:

1. **Missing the real need**: asking for a local workaround, an intermediate means, or optimizing something that shouldn't exist at all.
2. **Solution smuggling (XY problem)**: bundling half-baked methods (*"add Redis + cron + rewrite in Go"*) or unverified root-cause guesses (*"it must be Python's GIL"*) right next to the goal. Once those words enter the context window, **anchoring bias** traps even the strongest model inside a suboptimal search space.

## What it does

- **Tests if the need is real first (Delete First)**: asks what actually breaks if you don't do this at all, and checks whether your literal ask is merely an intermediate step or a workaround for an upstream flaw.
- **Separates 5 conflated objects**: splits *Observations*, *Interpretations / Causal Hypotheses*, *True Hard Constraints*, *Smuggled Solutions (HOW)*, and *True Outcome* — never upgrading a user's guess into a verified fact.
- **Applies the Double Constraint Test**: keeps a constraint only if it passes both *non-negotiability* (real legal/physical/contractual boundary) and *non-replaceability* (*"could this be different while achieving the exact same outcome?"*). Ambiguous ones are flagged for 1-click rescue.
- **Zero new smuggling & Zero pink-elephant anchoring**: never replaces your stripped method with its own pet solution, and never writes *"don't use X"* inside the distilled prompt (mentioning X still anchors attention).
- **Clean-Room Subagent Execution**: because your original biased prompt remains in the current conversation history, choosing isolated execution spawns a fresh subagent with **only** the approved pure prompt and required file paths — never your raw message or the stripped list.

## Repository structure

```text
unbias/
├── SKILL.md                 # Core skill specification & clean-room protocol
├── references/
│   └── examples.md          # Cross-domain before/after examples (engineering, ML, writing, ops)
├── README.md
├── README.zh-CN.md
├── LICENSE
└── .gitignore
```

The repository itself is the skill directory. `SKILL.md` follows the open [Agent Skills specification](https://agentskills.io/specification).

## Install

### One-command install with `npx` (recommended)

Works directly with the open [`skills`](https://github.com/vercel-labs/skills) CLI:

```bash
npx skills add xtnntn/unbias -g -y
```

Or specify target clients explicitly:

```bash
npx skills add xtnntn/unbias \
  -g \
  -a claude-code \
  -a codex \
  -s unbias \
  -y
```

### Manual install (shared canonical copy)

Clone once into `~/.agents/skills/unbias` and symlink to any client that uses its own skills directory:

```bash
git clone https://github.com/xtnntn/unbias.git ~/.agents/skills/unbias

# Claude Code
mkdir -p ~/.claude/skills
ln -s ~/.agents/skills/unbias ~/.claude/skills/unbias

# Codex
mkdir -p ~/.codex/skills
ln -s ~/.agents/skills/unbias ~/.codex/skills/unbias
```

*(Antigravity / Gemini CLI discovers `~/.agents/skills/` directly if `~/.gemini/config/skills` points to it, or clone into `~/.gemini/config/skills/unbias`.)*

## Usage

Trigger naturally whenever you have a messy idea, a suspiciously prescriptive request, or want to double-check whether you're solving the right problem before committing:

- *"Use `unbias` to check if this is a real need and strip my preconceived approach: ..."*
- *"用 `unbias` 帮我看看这是不是真需求，去掉我的做法：……"*
- *"别被我带偏，把这段话提纯成纯净需求：……"*

You will receive:
1. **Real-Need Verdict** (`✅ Real Need` / `🔄 Shifted Goal` / `⚠️ Suspected Pseudo-Need`)
2. **Copy-ready Pure Intent Prompt** (single zero-bias code block)
3. **Stripped Assumptions & Preconceived Approaches Table** (so you can rescue any true hard constraint)
4. **Next-step choice**: copy to a fresh chat, reply **"隔离执行" / "run isolated"** to launch a clean-room subagent, or restore specific constraints first.

## Inspirations & Acknowledgments

`unbias` synthesizes battle-tested ideas from the open-source Agent Skills community with a dedicated zero-anchoring execution protocol:
- Five-object separation (`Observation ≠ Hypothesis ≠ Solution`) inspired by [`ordinary-s/falsify-the-problem`](https://github.com/ordinary-s/falsify-the-problem)
- Phase 0 *Delete First* framing inspired by [`danyuchn/first-principles-skill`](https://github.com/danyuchn/first-principles-skill)
- *"Could this be different?"* replaceability filter inspired by [`juxt/allium`](https://github.com/juxt/allium)

## License

[MIT](LICENSE)
