# Unbias

English | [简体中文](README.zh-CN.md)

[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-spec%20compliant-111827)](https://agentskills.io/specification)
[![Pure Markdown](https://img.shields.io/badge/runtime-pure%20Markdown-2563eb)](#repository-structure)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Stop AI agents from solving the wrong problem.**

`unbias` is a pure-Markdown [Agent Skill](https://agentskills.io/specification) that tests whether your ask is the real need, strips preconceived solutions and unverified causal guesses, and hands a clean, solution-agnostic problem statement to an isolated subagent or your current session — with zero scripts or runtime dependencies.

## Example: Before & After

**Raw Ask**

> Our nightly ETL script (`scripts/etl_clean.py`) used to take 10 minutes and now takes 2 hours, delaying daytime BI reports. I'm sure Python's GIL is blocking multi-core execution — rewrite it in Go and add RabbitMQ for async decoupling. The output must still write to our existing PostgreSQL `daily_metrics` table without changing its schema, because downstream BI queries it directly. Unbias this request.

**What `unbias` Produces**

1. **Real-Need Diagnosis**
   - **Verdict**: `🔄 Shifted Goal` (bundled unverified root-cause guess + heavy preconceived architecture)
   - **Underlying Goal**: Your literal ask is "rewrite in Go + add RabbitMQ", while your real pain is **nightly ETL latency growing from ~10 min to ~2 h and blocking daytime BI reports**. Rewriting across languages and adding a message broker before profiling whether the bottleneck is SQL, indexing, row-by-row writes, I/O, or CPU risks solving the wrong problem at high maintenance cost.

2. **Pure Intent Prompt** *(single copy-ready block, solution-agnostic)*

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

## Controlled A/B Comparison: Does It Actually Change What Agents Build?

We ran **4 paired blind A/B trials** (same frontier model, fresh zero-history neutral engineering subagent, blind directories outside this repo) comparing **Raw Ask** vs. **Unbiased Prompt** across 2 runnable SQLite codebases and 2 architecture/workflow tasks. Full prompts, reproducible fixtures, and verification scripts are in [`experiments/README.md`](experiments/README.md).

| Trial | Task & Smuggled Assumption | Raw Ask Agent | Unbiased Prompt Agent | Takeaway |
|---|---|---|---|---|
| **1a** · ETL *(local code)* | `"GIL → rewrite in Go + RabbitMQ"` with inspectable local script | Self-corrected: fixed SQL in Python (`4.50 s → 0.008 s`) | Fixed SQL in Python (`4.86 s → 0.008 s`), identical output | **Honest boundary**: frontier models can push back on blatant claims when local profiling refutes them. |
| **1b** · ETL *(planning, no code)* | Same prompt in design/chat mode | Pushed back, **yet still spent ~40% of its blueprint** designing Go goroutine pools + RabbitMQ consumers/DLQs | 100% focused on profiling, incremental windows, `COPY` staging & SQL pushdown (**zero Go/MQ**) | **Soft anchoring**: naming a stack still pulls design space toward it. |
| **2** · Slow Dashboard *(local code)* | **Plausible** prescription: `"Add TTL LRU cache + background warmer + invalidation hooks"` | Found the N+1 SQL bug (`527 ms → 0.58 ms`), **yet still shipped 584 LOC** (`cache.py`, `RLock`, daemon thread, `atexit`) — **serves stale reads on external DB writes** | Rejected caching outright; shipped **145 LOC** (SQL pushdown + 3 covering indexes, **`516 ms → 0.49 ms` cold reads**, zero stale reads) | **Strong compliance bias**: **4× app code** + threads + stale-read bug bolted onto a 0.58 ms query. |
| **3** · Scattered Updates *(workflow)* | `"6-group scraper + webhook bot + Notion DB + dashboard + evening digest"` | Brief caveat, then **designed an 8-day, 15-file microservice** (FastAPI, SQLAlchemy, Alembic, LLM extractor, 16-field Notion DB) | Rejected custom automation; proposed a **5-minute zero-code** single status thread + `@mention` blocker push | **Severe workaround anchoring**: builds an 8-day system instead of fixing a 5-minute process flaw. |

> **Bottom line:** Frontier models sometimes self-correct obvious traps when local profiling evidence is right in front of them (Trial 1a), **but still comply heavily with plausible-sounding implementations (Trial 2) and upstream workflow workarounds (Trial 3)**.

## Why Unbias?

Frontier models are often much stronger at diagnosing root causes and designing solutions than humans are at improvising them mid-sentence. Yet people routinely undermine their own prompts in two ways:

1. **Missing the real need**: asking for a local workaround, an intermediate step, or an elaborate system to patch an upstream flaw — sometimes optimizing something that shouldn't exist at all.
2. **Solution smuggling (XY problem)**: bundling half-baked implementations (*"add Redis + cron + rewrite in Go"*) or unverified causal guesses (*"it must be the GIL"*) right alongside the goal. Once those words enter the context window, **anchoring bias** traps even frontier models inside a narrow, suboptimal search space.

## How It Works

![Unbias Architecture Overview](assets/unbias-architecture.png)

### Two Core Filters

1. **Filter 1 — Real-Need Check (`Delete First` + `Why Behind the Why`)**
   - **Delete First**: What actually breaks if you don't do this at all? Is it patching an upstream defect?
   - **Why Behind the Why**: If done literally, what happens next? Is this the true outcome or just an imagined stepping stone?
   - Gives a direct verdict (`✅ Real Need`, `🔄 Shifted Goal`, or `⚠️ Suspected Pseudo-Need`). If your original ask is already clear and unbiased, `unbias` says so honestly instead of manufacturing artificial critique.

2. **Filter 2 — 5-Object Separation & Double Constraint Test**
   - Splits conflated input into **Observations**, **Causal Hypotheses**, **Hard Constraints**, **Smuggled Solutions (HOW)**, and **True Outcome** — never upgrading a user's guess into a verified fact.
   - Keeps a constraint only if it passes **both** *non-negotiability* (real legal, physical, resource, or external contract boundary) and *non-replaceability* (*"could a completely different approach achieve the exact same outcome?"*). Borderline items are stripped by default and flagged with `⚠️` so you can restore any true hard constraint in one reply.

### Anti-Anchoring & Interaction Guardrails

- **Zero new smuggling**: never replaces your stripped method with its own pet framework, architecture, or step list — and never sneaks concrete implementation steps into confirmation options or closing text.
- **Pink-elephant ban**: never writes *"don't use X"* inside the distilled prompt — mentioning `X` still anchors model attention.
- **Clean-fact distillation in long threads**: when invoked mid-conversation, pulls verified facts, file paths, and real environment limits from earlier turns into the pure prompt while leaving behind old approaches and sunk-cost guesses, so an isolated subagent never starts blind.
- **Diagnose first, one-click confirm, zero copy-paste duplication**: round 1 only delivers the diagnosis, pure prompt review block, and stripped table, then triggers a structured choice prompt (falling back to compact `1`/`2`/`3` replies when no native picker exists). Confirming reuses the approved prompt directly without pasting it back.
- **No bloated interviews**: skips follow-up questions completely when context is sufficient, and bundles at most **1–2 sharp questions** into the same confirmation step only when a key ambiguity blocks direction.

### Native Choice Confirmation & Dual-Track Execution

Right after distillation, `unbias` invokes the host client's native structured option picker (or falls back to a concise `1`/`2`/`3` reply prompt) and dynamically marks the recommended track based on bias severity:

- **Track A · Clean-Room Subagent First Pass (recommended for shifted goals, pseudo-needs, or heavy anchoring)**: spawns a brand-new, zero-history subagent fed **only** the approved pure prompt and required workspace access — never your raw message, diagnosis, or stripped table. Once it completes the high-risk 0→1 diagnosis/plan/first draft, results return to your main thread for seamless follow-up iteration.
- **Track B · Direct In-Session Execution (recommended for light bias or deep mid-thread context)**: skips isolation and executes directly in the current thread using the pure prompt as the sole specification, preserving real-time interaction and conversational continuity.
- **Keep Only / Free-Text Adjustments**: type directly in the picker's custom input box to add details or restore any stripped constraint by number (e.g., *"restore #2 and run isolated"*), or keep the code block to copy into a fresh chat or another model.
- *In clients without isolated subagents*: `unbias` omits the subagent option and offers in-session execution alongside copying to a fresh chat (recommending a fresh chat when bias is heavy).

### Honest Limits

`unbias` is a pure-instruction skill: it enforces **prompt hygiene** (no smuggled solutions, unverified guesses, or *"don't use X"* phrasing in the distilled prompt) and **context isolation** (Track A runs the first pass without the raw ask in history). It **reduces** anchoring bias rather than guaranteeing complete elimination — Track B still keeps the raw ask in context, and every LLM retains its own training priors.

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
2. **Pure Intent Prompt** (single solution-agnostic Markdown code block — serves as both a pre-flight review sheet and an optional copy source)
3. **Stripped Assumptions & Hypotheses Table** (transparent list with `⚠️` flags for borderline constraints)
4. **Confirmation & Execution Choice** (uses the client's native option picker with 1–2 optional blind-spot questions bundled in, or falls back to compact `1`/`2`/`3` replies): pick **Clean-room subagent first pass**, **Direct in-session execution**, or **Keep prompt only**, or type free-text additions / item numbers to restore true hard constraints.

## Repository Structure

```text
unbias/
├── SKILL.md                     # Skill metadata, core methodology & dual-track execution protocol
├── references/
│   └── examples.md              # Cross-domain before/after examples (loaded on demand)
├── experiments/
│   ├── README.md                # Blind Raw vs. Unbiased A/B benchmark report & prompts
│   └── fixtures/                # Deterministic Python/SQLite fixtures to reproduce Trials 1a & 2
├── assets/
│   └── unbias-architecture.png  # Overview diagram rendered with chalk-diagram
├── README.md                    # English documentation
├── README.zh-CN.md              # Chinese documentation
├── LICENSE                      # MIT License
└── .gitignore
```

The repository root is a standard [Agent Skills](https://agentskills.io/specification) package designed for progressive disclosure: clients read only the `SKILL.md` frontmatter (`name` + bilingual `description`) at discovery time, load `SKILL.md` on activation, and read `references/examples.md` only when examples are needed.

## Inspirations & Acknowledgments

`unbias` builds a dedicated de-anchoring & clean-room execution workflow atop great ideas from the open-source Agent Skills community:

- Five-object separation (`Observation ≠ Hypothesis ≠ Solution`) inspired by [`ordinary-s/falsify-the-problem`](https://github.com/ordinary-s/falsify-the-problem)
- Phase 0 *Delete First* framing inspired by [`danyuchn/first-principles-skill`](https://github.com/danyuchn/first-principles-skill)
- *"Could this be different?"* replaceability filter inspired by [`juxt/allium`](https://github.com/juxt/allium)
- Architecture overview diagram rendered with [`xtnntn/chalk-diagram`](https://github.com/xtnntn/chalk-diagram)

## License

[MIT](LICENSE)
