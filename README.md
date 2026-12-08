# Unbias

English | [简体中文](README.zh-CN.md)

[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-spec%20compliant-111827)](https://agentskills.io/specification)
[![Pure Markdown](https://img.shields.io/badge/runtime-pure%20Markdown-2563eb)](#repository-structure)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A client-agnostic, all-domain Agent Skill that **tests whether your ask is a real requirement**, uncovers the unspoken underlying goal, and strips away premature solutions, unverified causal guesses, and XY-problem anchoring — producing a solution-agnostic, zero-anchoring prompt ready for a fresh session or clean-room subagent execution.

Built on the open [Agent Skills specification](https://agentskills.io/specification) as a pure-instruction skill (zero scripts, zero runtime dependencies). Works across engineering, research, workflows, product, and writing in any skills-compatible agent client — and degrades cleanly to copy-paste in any LLM chat UI.

```text
Raw Human Ask (mixed goal + half-baked solution + guessed root cause)
  ├─ Filter 1 · Reality Check     Delete First + Why Behind the Why
  │                               → ✅ Real Need / 🔄 Shifted Goal / ⚠️ Suspected Pseudo-Need
  ├─ Filter 2 · 5-Object Split    Observation ≠ Hypothesis ≠ Hard Constraint ≠ Smuggled HOW ≠ True Outcome
  ├─ Output   · Pure Prompt       Zero solution smuggling · Zero "pink elephant" negative anchoring
  └─ Optional · Clean-Room Run    Fresh isolated subagent (or new chat) fed ONLY the distilled prompt
```

## Example: Before & After

**Raw Ask**

> Our nightly ETL script (`scripts/etl_clean.py`) used to take 10 minutes and now takes 2 hours, delaying daytime BI reports. I'm sure Python's GIL is blocking multi-core execution — rewrite it in Go and add RabbitMQ for async decoupling. The output must still write to our existing PostgreSQL `daily_metrics` table without changing its schema, because downstream BI queries it directly. Unbias this request.

**What `unbias` Produces**

1. **Real-Need Diagnosis**
   - **Verdict**: `🔄 Shifted Goal` (bundled unverified root-cause guess + heavy preconceived architecture)
   - **Underlying Goal**: Your literal ask is "rewrite in Go + add RabbitMQ", while your real pain is **nightly ETL latency growing from ~10 min to ~2 h and blocking daytime BI reports**. Rewriting across languages and adding a message broker before profiling whether the bottleneck is SQL, indexing, row-by-row writes, I/O, or CPU risks solving the wrong problem at high maintenance cost.

2. **Pure Intent Prompt** *(single copy-ready block, zero anchoring)*

   ```markdown
   ### Core Goal
   Identify the root cause of the severe runtime degradation in `scripts/etl_clean.py` and reliably speed up daily data cleaning so it no longer delays daytime operations or downstream BI reporting.

   ### Observed Facts & Inputs
   - Target script: `scripts/etl_clean.py` (reported to run nightly on a schedule).
   - Observed symptom: Runtime grew from ~10 minutes to ~2 hours and now spills into daytime hours, impacting downstream reports.

   ### Hard Constraints
   - Output contract is immutable: cleaned results must continue writing to the existing PostgreSQL `daily_metrics` table with no schema changes (direct dependency of downstream BI reports).

   ### Acceptance Criteria
   - Root cause is established from concrete code/profiling evidence before proposing changes.
   - Daily run completes reliably within the overnight window (back near the ~10-minute level or better), preserves exact data semantics, and minimizes operational complexity.

   Reasoning from first principles, independently diagnose the true bottleneck first and choose the most robust, cost-effective solution without being bound to any default approach.
   ```

3. **Stripped Assumptions & Preconceived Approaches**

   | # | From Original Ask | Category | Why Stripped (What It Anchors) | Distilled Intent |
   |---|---|---|---|---|
   | 1 | "Python's GIL is blocking multi-core execution" | Unverified Hypothesis | Presenting a guess as fact locks diagnosis onto CPU/GIL when ETL slowdowns are often SQL, indexing, or I/O | Empirically locate the actual bottleneck |
   | 2 | "Rewrite in Go" | Smuggled Solution | Cross-language rewrite carries high build/dual-stack maintenance cost when a targeted fix may suffice | Significantly reduce script runtime |
   | 3 | "Add RabbitMQ for async decoupling" | Smuggled Solution | Introducing a persistent broker for a nightly batch job expands failure modes without proving async queuing helps | Prevent overnight jobs from blocking daytime BI |

> More complete before/after walkthroughs across **engineering, workflow pseudo-needs, ML research, and technical writing** are in [`references/examples.md`](references/examples.md) *(currently in Chinese)*.

## Why Unbias?

Frontier models are often much stronger at diagnosing root causes and designing solutions than humans are at improvising them mid-sentence. Yet people routinely undermine their own prompts in two ways:

1. **Missing the real need**: asking for a local workaround, an intermediate step, or an elaborate system to patch an upstream flaw — sometimes optimizing something that shouldn't exist at all.
2. **Solution smuggling (XY problem)**: bundling half-baked implementations (*"add Redis + cron + rewrite in Go"*) or unverified causal guesses (*"it must be the GIL"*) right alongside the goal. Once those words enter the context window, **anchoring bias** traps even frontier models inside a narrow, suboptimal search space.

## How It Works

### Two Core Filters

1. **Filter 1 — Real-Need Check (`Delete First` + `Why Behind the Why`)**
   - **Delete First**: What actually breaks if you don't do this at all? Is it patching an upstream defect?
   - **Why Behind the Why**: If done literally, what happens next? Is this the true outcome or just an imagined stepping stone?
   - Gives a direct verdict (`✅ Real Need`, `🔄 Shifted Goal`, or `⚠️ Suspected Pseudo-Need`). If your original ask is already clear and unbiased, `unbias` says so honestly instead of manufacturing artificial critique.

2. **Filter 2 — 5-Object Separation & Double Constraint Test**
   - Splits conflated input into **Observations**, **Causal Hypotheses**, **Hard Constraints**, **Smuggled Solutions (HOW)**, and **True Outcome** — never upgrading a user's guess into a verified fact.
   - Keeps a constraint only if it passes **both** *non-negotiability* (real legal, physical, resource, or external contract boundary) and *non-replaceability* (*"could a completely different approach achieve the exact same outcome?"*). Borderline items are stripped by default and flagged with `⚠️` so you can restore any true hard constraint in one reply.

### Anti-Anchoring & Interaction Guardrails

- **Zero new smuggling**: never replaces your stripped method with its own pet framework, architecture, or step list.
- **Pink-elephant ban**: never writes *"don't use X"* inside the distilled prompt — mentioning `X` still anchors model attention.
- **Diagnose first, never jump ahead**: round 1 only delivers the diagnosis, pure prompt, and stripped table; it never executes until you confirm.
- **No bloated interviews**: skips follow-up questions completely when context is sufficient, and asks at most **1–2 sharp questions** only when a key ambiguity blocks direction.

### Clean-Room Execution (Optional)

Because your original biased wording stays in the current conversation history, executing directly in the same thread still risks implicit anchoring.

- **In clients with isolated subagent support**: replying **`"run isolated"`** (or **`「隔离执行」`**) spawns a brand-new, zero-history subagent fed **only** the approved pure prompt and required file paths — never your raw message, diagnosis, or stripped table.
- **In clients without isolated subagents**: `unbias` explicitly notes that the current thread carries raw bias and recommends pasting the single pure prompt block into a fresh session (or continuing in-place only if you confirm).

## When to Use — and When Not To

| Great fit | Skip `unbias` |
|---|---|
| **Engineering & debugging**: slow systems, architecture redesigns, bug hypotheses mixed with proposed rewrites | **Explicit mechanical commands**: *"run `pytest -k auth`"*, *"bump version to 1.2.0"* |
| **Workflows & ops**: automation ideas that might be patching a process/coordination problem | **Exact surgical edits**: *"rename `foo` to `bar` on line 42"* |
| **Research & experiments**: ML/data hypotheses bundled with ad-hoc hyperparameter tweaks | **Simple factual Q&A**: straightforward lookups that need no distillation |
| **Writing & strategy**: articles, memos, or decks constrained by rigid templates that hurt the goal | **Already-clean prompts**: clear goal + facts + real constraints with no smuggled solution |

## Install

### Option 1: Open `skills` CLI (Recommended)

Works with the open [`skills`](https://github.com/vercel-labs/skills) CLI across supported Agent Skills clients:

```bash
# Interactive install (choose project vs. global and target clients)
npx skills add xtnntn/unbias

# Install globally across detected clients
npx skills add xtnntn/unbias -g

# Target specific clients explicitly (example)
npx skills add xtnntn/unbias -g -a claude-code -a codex -a cursor
```

Update anytime with `npx skills update`.

### Option 2: Manual Install (Git Clone / Symlink)

Clone into your client's skills directory, or keep one shared canonical copy in `~/.agents/skills/unbias` and symlink it into any client that reads a different path:

```bash
git clone https://github.com/xtnntn/unbias.git ~/.agents/skills/unbias

# Examples for client-specific skill directories:
# Claude Code
mkdir -p ~/.claude/skills && ln -s ~/.agents/skills/unbias ~/.claude/skills/unbias

# Codex
mkdir -p ~/.codex/skills && ln -s ~/.agents/skills/unbias ~/.codex/skills/unbias

# Project-local install (for clients reading .agents/skills/ or .cursor/skills/)
mkdir -p .agents/skills && ln -s ~/.agents/skills/unbias .agents/skills/unbias
```

### Option 3: Any LLM Chat UI (No CLI Required)

Because `unbias` is pure Markdown with zero code dependencies, you can copy [`SKILL.md`](SKILL.md) directly into custom instructions, a system prompt, a Claude Project, or a Gem and use the same workflow with manual copy-paste into a fresh chat.

## Usage

Invoke naturally in English or Chinese whenever you want to pressure-test an idea or remove implementation bias before committing:

- *"Use `unbias` to check if this is a real need and strip my preconceived approach: ..."*
- *"Don't get anchored by my proposed fix — distill this into a clean prompt: ..."*
- *"用 `unbias` 帮我看看这是不是真需求，去掉我的做法：……"*
- *"别被我带偏，把这段话提纯成纯净需求：……"*

Output language automatically matches your input and always follows the same compact contract:

1. **Real-Need Diagnosis** (`✅ Real Need` / `🔄 Shifted Goal` / `⚠️ Suspected Pseudo-Need` + one-line underlying goal)
2. **Pure Intent Prompt** (single copy-ready Markdown code block)
3. **Stripped Assumptions & Hypotheses Table** (transparent list with `⚠️` flags for borderline constraints)
4. **Key Blind-Spot Questions** *(optional — omitted when context is sufficient; max 1–2 sharp questions)*
5. **Next Step**: copy to a fresh chat, reply **`"run isolated"`** / **`「隔离执行」`** for clean-room execution, or reply with item numbers to restore true hard constraints.

## Repository Structure

```text
unbias/
├── SKILL.md                 # Skill metadata, core methodology & clean-room protocol
├── references/
│   └── examples.md          # Cross-domain before/after examples (loaded on demand)
├── README.md                # English documentation
├── README.zh-CN.md          # Chinese documentation
├── LICENSE                  # MIT License
└── .gitignore
```

The repository root is a standard [Agent Skills](https://agentskills.io/specification) package designed for progressive disclosure: clients read only the `SKILL.md` frontmatter (`name` + bilingual `description`) at discovery time, load `SKILL.md` on activation, and read `references/examples.md` only when examples are needed.

## Inspirations & Acknowledgments

`unbias` builds a dedicated zero-anchoring & clean-room execution workflow atop great ideas from the open-source Agent Skills community:

- Five-object separation (`Observation ≠ Hypothesis ≠ Solution`) inspired by [`ordinary-s/falsify-the-problem`](https://github.com/ordinary-s/falsify-the-problem)
- Phase 0 *Delete First* framing inspired by [`danyuchn/first-principles-skill`](https://github.com/danyuchn/first-principles-skill)
- *"Could this be different?"* replaceability filter inspired by [`juxt/allium`](https://github.com/juxt/allium)

## License

[MIT](LICENSE)
