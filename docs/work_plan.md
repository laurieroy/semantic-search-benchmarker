# Work Plan: Semantic Document Search Engine & Empirical Retrieval Benchmarking

Companion to `docs/assignment.md` (the spec) and `AGENTS.md` (rules and
invariants). Milestones follow the spec's step order: environment & data →
untouched AI baseline → cross-model audit → test-first hardening → UI →
packaging → submission. Tick a box only after you have checked it yourself.

## Working rules (every milestone)

1. **One agent task per milestone.** Prompts name the milestone and nothing
   more. If scope is ambiguous, the agent states its assumed scope in one
   line and waits.
2. **Spec lives in the repo.** `docs/assignment.md` in `/docs`,
   `AGENTS.md` at root.
3. **Tests first.** Agent writes tests, confirm they fail, then implement
   until green.
4. **You are the gate.** Run `uv run pytest -v` yourself and skim the diff
   before moving on.
5. **Root cause before fix.** State the symptom (what you observe) and the
   root cause (what is actually wrong) in one line each.
6. **Every real bug gets logged.** Bug, evidence, one-line root cause, fix
   commit — in `ai_prompt_log.md`.
7. **Real input before done.** Chunking, indexing, and benchmarking run
   against the real `corpus/` and `data/eval_queries.json`, not just
   synthetic test strings.
8. **Commit after each green milestone**; one finding per commit.

**Start:** agent gives `git switch -c mN-<word>` as the first step.

**Design checkpoint (implementation milestones):** before the first test,
the agent proposes and you approve:
- **Seams under test:** the public interfaces tests will cross, one line
  each on what that seam catches and misses.
- **Interface:** inputs, outputs, error modes, config, lifecycle.
- **Owner:** tokenization, normalization, ground-truth matching, and
  metric math each have exactly one home — no duplicated rules.

**Boundary review:** any new splitter, tokenizer, metric, or opened
resource gets a `boundary-review` pass before merge. This project's
checklist (§4 Step 3): ground-truth leakage, distance-vs-similarity
inversion, query/document tokenizer mismatch, severed code fences,
MRR miss = 0.0.

**Independent review:** before merge, the milestone's diff gets a second
look — different model/session, review skill, or automated reviewer.
Every milestone, never batched to the end.

**End — command card**, one numbered block: test → QA → commit → merge.
Done when:
- [ ] `uv run pytest -v` green, run by you
- [ ] Every committed file rechecked for secrets / personal data /
      local paths
- [ ] Boundary review + independent review done
- [ ] `ai_prompt_log.md` entry: bugs with evidence, root cause, fix
      commit, escaped defects (or "none found")
- [ ] Committed and merged to `main`

## Progress

| # | Milestone | Spec | Branch | Status | Escapes (by origin) |
|---|---|---|---|---|---|
| M1 | Environment & data prep | §4.1 | m1-data | ◐ | |
| M2 | Untouched AI baseline | §4.2 | m2-baseline | ✓ | 4 (F1–F4) |
| M3 | Cross-model audit — review only | §4.3 | m3-audit | ◐ | |
| M4 | Hardening + QA suite | §4.3, §4.5 | m4-tests | ◐ | |
| M5 | SearchWorkbench UI | §4.4 | m5-ui | ☐ | |
| M6 | Packaging + README | §5–§7 | m6-packaging | ☐ | |
| M7 | Video + submission | §6 | main | ☐ | |

Track escaped defects by the milestone that *introduced* them — the
per-origin count shows which gate is leaky.

## Escaped-defect policy

Late fixes land on a `fixes` branch off main (one branch per batch,
merged promptly), each fix its own commit, logged with origin milestone.

## M1: Environment & data prep

**Why:** the baseline and every benchmark run query this corpus; ground
truth must exist and stay stable before any code touches it.
- [x] Repo scaffolded with uv; `corpus/` populated (Fastify + pydantic
      docs) — commits `3341753`, `6916aa7`
- [x] `data/eval_queries.json` is `[]` — ≥15 labeled queries (mix of
      exact-identifier and conceptual), ground truth → stable section
      headers or unique text spans, never chunk indices
- [x] `corpus/api_spec_sample.md` is empty — fill it or remove it
- [x] `DESIGN_NOTES.md` open decisions resolved: embedding model, vector
      store, fastapi/uvicorn, Python 3.13 vs spec's 3.11
- [x] Clean rebuild: `uv sync` from scratch, corpus totals 20–30+ pages

## M2: Untouched AI baseline

**Why:** the audit (and the video's before/after) needs raw AI output.
**Agent:** run the §4 Step 2 starter prompt, adapted only for locked
`DESIGN_NOTES.md` decisions. Generates `chunking.py`, `indexer.py`,
`search.py`, `benchmarker.py`. No refining, no self-correction, no tests.
- [x] Exact prompt + model logged verbatim in `ai_prompt_log.md`
- [x] Raw output committed alone, tagged `baseline`
- [x] Real run against the real corpus; outcome logged as-is
- [x] Failures noted, not fixed (this milestone has no green-test gate)

## M3: Cross-model audit — review only

**Why:** same-model review shares blind spots. Different session and
model than M2; if impossible, log it and downgrade confidence.
**Agent:** audit the baseline against §4 Step 3 plus the AGENTS.md
invariants. Find and explain; edit nothing.
- [x] Ground-truth leakage; cosine distance vs. similarity inversion;
      BM25 query/document tokenization mismatch; severed code blocks;
      MRR edge cases (missed items score `0.0`)
- [x] Each finding: file/line, severity, one-line root cause, verdict
      (fix in M4 / accept + why). ≥2 to fix; aim for 4. — 4 to fix
      (F1–F4), 2 accepted (F5, F6)

## M4: Hardening + QA suite

**Why:** the metric and retrieval code is the graded core and is testable
without a live model. Seams: `chunking`, `indexer`, `search`,
`benchmarker` public functions.
- [x] `test_chunking.py`: fixed-size token overlap integrity; intact
      Markdown code fences in structure-aware chunks
- [x] `test_retrieval.py`: BM25 ranks an exact rare identifier at rank 1;
      dense retrieves a zero-keyword conceptual paraphrase in top-K
- [x] `test_benchmarks.py`: deterministic mock rankings verify Hit Rate
      and MRR math
- [x] Audit findings fixed, one commit each; ≥2 real fixes with
      before/after diffs logged (spec requirement)

**Real input:** benchmark runs end-to-end against the real corpus and
eval set; figures recorded in `ai_prompt_log.md`.

## M5: SearchWorkbench UI (`src/app.py`)

**Why:** §4 Step 4 + demo surface.
- [x] Live Search Comparator: query input, K selector, side-by-side
      BM25 vs. Dense results, score readouts, highlighted matching terms
- [x] Benchmark Dashboard: "Run Benchmark" trigger, comparison table +
      bar chart (Hit Rate@K, MRR@K, latency across BM25, Dense 256,
      Dense 1024, Dense structure-aware), failure-analysis panel
- [x] Errors shown friendly; no stack traces in the UI
- [x] Browser QA pass runs the demo flow with no terminal

## M6: Packaging + README

- [x] Streamlit Community Cloud deploy OR working `Dockerfile` +
      `docker-compose.yml` — container builds and serves
      (`localhost:8501/healthz` → 200); Cloud deploy is user-side
      post-push (repo prep: `requirements.txt`, `st.secrets` bridge)
- [x] Prune unused declared deps (e.g. `fastapi`/`uvicorn` if unused)
      before packaging, not after
- [x] README per §7: Mermaid architecture diagram, `uv` setup, corpus +
      eval dataset notes, empirical benchmark table, 2-paragraph
      reflection, run commands, audit log summary; every command re-run


Never cut: prompt log, code-fence integrity, the single shared tokenizer,
ground truth by header/span (never chunk index), MRR miss = 0.0,
normalized vectors ranked by similarity.
