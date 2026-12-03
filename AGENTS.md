# semantic-search-benchmarker

End-to-end semantic document search engine and empirical retrieval benchmarker:
Markdown/HTML technical docs -> Fixed vs. Structure-Aware chunking -> Dual
indexing (Dense Vector + Sparse BM25) -> Unified search interface -> IR
benchmarking harness (Hit Rate@K, Recall@K, MRR@K, p50/p95 latency) ->
Streamlit SearchWorkbench UI. Work one milestone at a time: finish the code,
give the user the exact test and commit commands, then stop and wait.

## References (read on demand, do not duplicate here)
- `docs/assignment.md`: full spec, chunking and indexing §4 Step 2, audit
  checklist §4 Step 3, UI §4 Step 4, test criteria §4 Step 5, submission
  template §6, README §7
- `docs/work_plan.md`: per-milestone checklists, Definition of Done, demo
  script, rubric cross-check

## Stack
Python 3.11+, uv, pydantic (v2), chromadb (or vector store per
`DESIGN_NOTES.md`), rank-bm25, tiktoken, sentence-transformers or openai (per
`DESIGN_NOTES.md`), numpy, pandas, python-dotenv, Streamlit, pytest.

## Commands
- Install: `uv sync`
- Test: `uv run pytest -v`
- UI: `uv run streamlit run src/app.py`

## Retrieval and evaluation invariants (the durable contract)
- Dense embeddings: normalize vectors to unit length and rank by similarity
  (higher is better), never raw distance.
- BM25 tokenization: one shared tokenization function (lowercased,
  punctuation-stripped) used identically at corpus ingestion and query time.
- Ground-truth mapping: `data/eval_queries.json` maps queries to semantic
  section headers or unique source text spans, never chunk array indices.
- Code fence integrity: `StructureAwareChunker` never splits Markdown code
  blocks (` ``` `) across chunks.
- Metric math: `MRR@K` returns `0.0` on missed queries (no division by zero)
  and awards zero credit for relevant items outside top-K.

## Rules
- NEVER read, edit, print, or search `.env` files (or any real secrets),
  including via shell commands like `cat`, `grep`, `head`. Only `.env.example`
  may be edited, with placeholder values.
- Secrets and model names come from environment variables (`.env` locally via
  `python-dotenv`). Never hard-code keys or model names.
- Tests are deterministic and require no API keys or network calls: mock
  external embedding clients if an API model is used.
- Keep solutions simple and minimal. Do not add features or fixes beyond the
  current milestone.

## Working style
- Manual mode always: check with the user before doing anything. Do only what
  is specifically asked, nothing extra.
- Be concise. Short answers, no long explanations, recaps, or unrequested
  suggestions.
- No hallucination: if unsure, say so or ask. Never invent APIs, flags, file
  contents, or results.
- Never run git commands or uv/test commands (`uv init`, `uv sync`, `uv add`,
  `uv run pytest`, etc.). The user runs them. Give the exact command to run
  instead, then wait for the user to paste the output.
- Before telling the user to commit, recheck every file that will be committed
  for sensitive information (keys, tokens, passwords, emails, personal data,
  local paths) and report what was found, or that nothing was found.
- Milestone mechanics (branches, command cards, DoD gates) live in
  `docs/work_plan.md`.

## Design notes
- `DESIGN_NOTES.md` is the user's architecture decision log. The user makes
  every design call; the agent proposes options but never decides for them.
  Whenever a direction or trade-off is discussed, ask if they want to log it,
  and on yes, append one short line (decision + why, in the user's voice). Do
  not restate decisions here; this file stays stable.

## Prompt log
- `ai_prompt_log.md` is a graded deliverable: verbatim prompt, raw output,
  audit findings, and fixes. Append one entry per milestone (pre-authorized
  exception to manual mode). "Model used" = self-reported (e.g.,
  `devin/swe-2-high`).
- Log every real bug as it happens (failing test, wrong output, bad AI
  suggestion): show the bug, the evidence, the one-line root cause, and the
  commit where it was fixed.
- Include an "escaped defects" line per milestone: bugs found after that
  milestone's DoD was met.
- Log only what actually happened; "none found" is a valid entry.
```[cite: 1, 2, 3, 4, 5, 13]

---

### `docs/work_plan.md`

```markdown
# Work Plan: Semantic Document Search Engine & Empirical Retrieval Benchmarking

Companion to `docs/assignment.md`. Built with AI agents, gated by human review.

**How to use this file:** work top to bottom. Tick a checkbox only when its
*Definition of Done* is met and you have run the tests yourself. Commit after
every completed milestone.

---

## Working Rules (apply to every milestone)

1. **One agent task per milestone.** Never ask for the whole system at once.
2. **Spec lives in the repo.** Keep `docs/assignment.md` in `/docs` and
   `AGENTS.md` at the root.
3. **Tests first.** Agent writes tests, confirm they fail, then implement until
   green.
4. **You are the gate.** Run `uv run pytest -v` yourself and skim the diff
   before moving on.
5. **Root cause before fix.** Before touching code for a bug, state the symptom
   (what you observe) and the root cause (what is actually wrong) in one line
   each.
6. **Every real bug gets logged.** Record the bug, evidence, one-line root
   cause, and fix commit in `ai_prompt_log.md`.
7. **Real input before done.** Any milestone that ships chunking, indexing, or
   benchmarking is not done until it runs against the real 20 to 30 page
   `corpus/` and `data/eval_queries.json`, not just synthetic test strings.
8. **Commit after each green milestone** with a message saying what changed and
   why.

### Design checkpoint (every implementation milestone)

Before coding, the agent proposes and the user approves:
- **Responsibility:** what behavior does this module own?
- **Interface:** what must callers know (inputs, outputs, errors, config)?
- **Ownership:** where do tokenization, normalization, ground-truth matching,
  and metric math live? Avoid duplicating the same rule across modules.
- **Test surface:** which observable behaviors will tests verify?

Before marking the milestone done:
-