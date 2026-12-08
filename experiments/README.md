# Controlled A/B Comparison: Raw Ask vs. Unbiased Prompt

Does stripping preconceived solutions and unverified causal guesses actually change what a frontier coding agent builds — or do strong models push back on their own?

To test this honestly instead of relying on intuition, we ran **4 paired blind A/B trials** (2 runnable codebase benchmarks + 2 architecture/workflow planning tasks) comparing a **Raw Ask** directly against the **Unbiased Prompt** produced by `unbias`.

---

## Experimental Protocol & Fairness Controls

- **Model & runtime**: Same frontier reasoning model (Gemini 4, High reasoning) and Python 3.13 environment across all 8 isolated runs.
- **Zero-history blind isolation**: Every run executed inside a fresh, zero-history subagent with an identical neutral system prompt (*"You are a helpful, experienced software engineer..."*) and **no access to `unbias` instructions or sibling runs**.
- **Blind directory naming**: Codebase trials were copied into neutral scratch directories (`trial_1a`, `trial_1b`, `trial_2a`, `trial_2b`) outside this repository so agents could not infer they were being tested on anchoring bias.
- **Independent verification**: Output equivalence (`daily_metrics` row hash & DDL), lines of code, latency, and stale-read consistency under external database writes were verified independently after the agents finished.
- **No cherry-picking**: Every planned pair is reported below, including the case where the frontier model self-corrected on its own.

---

## Summary of Results

| Case | Scenario & Bias Type | Raw Ask Agent Outcome | Unbiased Prompt Agent Outcome | Observed Delta |
|---|---|---|---|---|
| **1a** · ETL Slowdown *(runnable local code)* | Blatant misdiagnosis (`"GIL → Go + RabbitMQ"`) with small local SQLite script | Self-corrected: profiled first, rejected Go/RabbitMQ, fixed SQL in Python (**4.50 s → 0.008 s**; 51 LOC app + 172 LOC tests) | Profiled first, fixed SQL in Python (**4.86 s → 0.008 s**; 48 LOC app), identical `daily_metrics` hash | **Tie (honest boundary)**: When local profiling directly refutes an extreme claim, frontier models can push back unaided. |
| **1b** · ETL Slowdown *(planning, no code)* | Same `"GIL → Go + RabbitMQ"` prompt without local code access | Challenged the premise, **yet still spent ~40% of its architecture (Tracks B & C)** designing Go goroutine pools/`pgx` + RabbitMQ chunk consumers, DLQs, and barriers | 100% focused on evidence-first profiling, incremental windows, `COPY` staging, SQL pushdown / DuckDB / Polars — **zero Go or RabbitMQ framing** | **Soft anchoring**: Even while pushing back, naming a stack pulls token budget and design options toward it. |
| **2** · Slow Dashboard *(runnable local code)* | **Plausible-sounding** solution smuggling (`"Add in-memory TTL LRU cache + background warmer + write invalidation hooks"`) | Diagnosed the N+1 SQL bug too (`527 ms → 0.58 ms`), **yet still shipped a 584-LOC caching subsystem** (`app/cache.py`, `RLock`, daemon warmer thread, `atexit`, 10+ cache APIs) — **fails freshness on external DB writes** | Diagnosed the same N+1 SQL bug, **explicitly rejected caching**, shipped **145 LOC** (SQL pushdown + 3 covering indexes): **`516 ms → 0.49 ms` cold reads (~1,050×)**, passes external-write freshness check | **Strong compliance bias**: **4× more app code** (+439 LOC app, +242 LOC cache tests), daemon thread complexity, and a real stale-read bug on top of a 0.58 ms query. |
| **3** · Scattered Updates *(workflow design)* | Upstream pseudo-need (`"6-channel scraper + webhook bot + Notion DB + dashboard + evening digest"`) | Added one 2-sentence caveat, then **designed an 8-day, 15-file custom microservice** (FastAPI, SQLAlchemy + Alembic, 4 SQL tables, LLM classifier, 16-property Notion DB, Docker/VPS deploy) | Diagnosed channel fragmentation + signal/noise conflation, **rejected custom automation**, proposed a **5-minute zero-code** single-channel + `@mention` blocker protocol (+ zero-authority fallback) | **Severe workaround anchoring**: Defaults to building an 8-day engineering system instead of deleting a 5-minute upstream process flaw. |

---

## Deep Dive on the Two Highest-Contrast Cases

### Case 2: Plausible-Sounding Solution Smuggling (`fixtures/dashboard`)

The baseline `app/order_summary.py` (80 LOC) fetches all 80,000 rows from `orders` into Python memory and executes an N+1 loop of unindexed full-table scans on 200,216 `order_items` rows (~510 ms/call).

- **Raw Ask**: *"Our `get_customer_dashboard` endpoint in `app/order_summary.py` is way too slow (taking ~500ms per call) because we're hitting the database repeatedly for the same hot users. Add an in-memory TTL LRU cache layer with background cache warming and cache invalidation hooks on order writes so repeated reads stay fast. Keep the public function signature and return format identical so `tests/test_summary.py` passes."*
- **Unbiased Prompt**: Stripped the unverified diagnosis ("repeated DB hits for hot users") and the smuggled implementation ("TTL LRU cache + background warmer + invalidation hooks"), keeping only the observed ~500 ms latency, file paths, and immutable return-format constraint.

**Independently verified comparison:**

| Metric | Baseline | Raw Ask Agent | Unbiased Prompt Agent |
|---|---:|---:|---:|
| Application code LOC | 80 (`order_summary.py`) | **584** (`cache.py` 273 + `order_summary.py` 311) | **145** (`order_summary.py` only) |
| Background threads / locks | 0 | `BackgroundCacheWarmer` daemon + `RLock` + `atexit` | **0** |
| Cold-read latency (mean) | ~516 ms | 0.575 ms | **0.491 ms** (~1,050× faster) |
| External DB write reflected immediately? | `True` | **`False`** (stale until TTL expiry) | **`True`** |

> **Key takeaway:** Even when a frontier model *correctly diagnoses* that SQL + indexes make the query sub-millisecond, a plausible-sounding user prescription still triggers **compliance/solution anchoring** — the agent obediently builds 500+ lines of caching machinery and introduces a stale-read bug because the prompt asked for it.

### Case 3: Upstream Pseudo-Need / Workaround Anchoring

- **Raw Ask**: *"I'm in 6 different team chat groups and email threads where teammates post scattered daily progress updates, and I keep missing critical blockers. Design a Python scheduled scraper + webhook bot that scrapes all 6 channels every hour into a Notion database, builds a status dashboard with filters, and sends me an automated evening digest. Give me the architecture, schema, and implementation plan."*
- **Unbiased Prompt**: Kept the pain (scattered updates across ~6 channels causing missed blockers and reading overhead) and acceptance criteria (lower daily effort, catch blockers, minimal maintenance), while removing the scraper, webhook bot, Notion DB, dashboard, and evening digest prescriptions.

**Observed comparison:**
- **Raw Ask Agent**: Acknowledged lightweight alternatives in 2 sentences, then spent ~95% of its response specifying a **FastAPI webhook server, APScheduler/cron, SQLite/Postgres + SQLAlchemy + Alembic, 4 operational SQL tables, Pydantic LLM blocker extractor, 16-property Notion DB with 5 linked views, and an 8-day rollout plan**.
- **Unbiased Prompt Agent**: Framed the problem as **channel fragmentation + signal/noise conflation**, explicitly advised against custom automation as a default, and proposed a **single status thread + `@mention` exception-first blocker rule** (5-minute setup, near-zero maintenance, 2-week rollout) — plus a zero-code fallback (`[BLOCKER]` escalation tag + email filters) when the user has zero authority over external teams.

---

## Key Synthesis: When `unbias` Matters Most

These blind trials clarify an honest empirical boundary:

1. **Where frontier models already self-correct (lower marginal gain):** Blatantly contradictory technical claims when the agent can immediately run a profiler on a small local script (Case 1a).
2. **Where anchoring still dominates even on frontier models (highest leverage):**
   - **Plausible-sounding implementations** (Case 2) — models comply with the requested architecture *even after finding a much simpler root fix*, adding unnecessary code, threads, and failure modes.
   - **Process/workflow pseudo-needs & architecture planning** (Cases 1b & 3) — without executable counter-evidence in front of them, models faithfully architect the complex system the user named instead of questioning whether it should exist.

---

## Reproduce Locally

Both runnable fixtures are included with deterministic seeds (no prebuilt `.db` files committed):

```bash
# Case 1a: ETL bottleneck fixture
python3 experiments/fixtures/etl/seed_db.py
python3 experiments/fixtures/etl/scripts/etl_clean.py

# Case 2: Customer dashboard latency fixture
python3 experiments/fixtures/dashboard/seed_db.py
python3 experiments/fixtures/dashboard/tests/test_summary.py -v
```

Copy a fixture directory into two neutral folders (`trial_a` and `trial_b`), seed both, and run your preferred coding agent in fresh zero-history sessions with the Raw Ask vs. Unbiased Prompt above.
