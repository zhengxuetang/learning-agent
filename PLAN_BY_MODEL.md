# Learning Agent Implementation Plan

**Goal** — Deliver optional LLM grading, a confirmation-gated daily push renderer, and persistent error review, then expose the learning workflow through FastAPI, a single-page dashboard, and Docker.

**Architecture** — Keep learning rules in `LearningEngine` and persistence in `Store`. The renderer reads the engine's plan and queue. The API and dashboard use the same seeded SQLite database, with the API delegating learning actions to the engine.

**Stack** — Python 3.11+, SQLite, pytest, FastAPI, Uvicorn, server-rendered HTML, Docker.

**Sources** — `CONTRACT.md` governs interfaces. `prompts/CODEX.md` and `prompts/ANTIGRAVITY.md` define deliverables. `README.md` and `SUPERVISOR.md` give baseline behavior and acceptance criteria.

## Execution order and boundaries

- Execute **C1 → C2 → C3 → A1 → A2 → A3** for the integrated delivery. A1 can be developed against M0 on the Antigravity branch because it consumes only frozen core interfaces. A2 requires A1's app and database wiring. A3 packages both. Rerun the full suite when integrating the branches.
- Preserve the existing model fields, four `TopicStatus` values, Store calls and defaults, and engine method signatures, including the existing optional `daily_plan(hours=8.0)` and `grade_quiz(..., correct_note="")` arguments. C1 uses the explicitly permitted constructor extension `LearningEngine(store, grader=None)`. C3 adds methods. Leave `CONTRACT.md` and all four tests in `tests/test_engine.py` intact.
- For each task, add the focused tests first, check that the new cases expose the missing behavior, implement, and rerun the focused suite and the complete suite with `PYTHONPATH=src python3 -m pytest -q` from the repo root. Use temporary or in-memory databases and stub external grading. Report changed files, new tests, and verbatim test output. For A1–A3 also capture actual curl output on a disposable seeded database.
- Use the checked-in seed for demos. Keep the stable seed statuses and coding ledger visible in the initial read-only demo. Run quiz and confirmation mutations only after capturing that initial state.

## C1 — Optional LLM grader with keyword fallback

**Goal** — Enable model-based grading when configured and preserve deterministic grading with every required keyword when offline.

**Files** — Create `src/learning_agent/llm_grader.py` and `tests/test_llm_grader.py`. Modify only the constructor and grading dispatch/common handling in `src/learning_agent/engine.py`.

**Interface compliance**

- Implement `LLMGrader.grade(question, reference_points: list[str], answer: str) -> tuple[bool, str]`. Without a nonblank `LLM_API_KEY`, return the result of `all(point.lower() in answer.lower() for point in reference_points)` and a useful message. Preserve substring matching and the empty-reference-list behavior.
- Add `grader=None` to `LearningEngine(store, grader=None)`. The default branch retains the original keyword calculation, result messages and writes. With a grader, pass `topic.quiz_question`, `topic.quiz_keywords`, and `answer`, then use its Boolean for the existing pass/fail state transitions. Return the injected grader's message for that branch. A failure still increments `wrong_count`, records a misconception, and inserts one error using `correct_note or topic.quiz_question`. A pass confirms the topic without recording a new error.

**Implementation**

- [ ] Use the standard-library HTTP client with a bounded timeout. Use an OpenAI-compatible chat completion request as the provider choice, with environment overrides `LLM_BASE_URL` and `LLM_MODEL` and documented defaults of `https://api.openai.com/v1` and `gpt-4o-mini`. Keep the key in the authorization header. Send the question, reference points and answer as data and request a JSON object with a Boolean `passed` and a string `message`.
- [ ] Validate both field types before using the decision. On timeout, transport or HTTP failure, invalid JSON, missing fields or invalid types, return the keyword result with a fallback message. A well-formed `passed: false` is a final grading result. Keep the HTTP call behind a private method so the tests can replace it.

**Tests and acceptance**

- [ ] Test no key and whitespace-only key with transport set to fail if called. Assert mixed-case matches, a missing keyword, and an empty list produce `True`, `False`, and `True`.
- [ ] Stub a successful provider response for a passing answer without the literal keywords, and a failing response for an answer that includes all keywords. Verify the actual verdict and message reach the caller. Parameterize fallback cases for a timeout, HTTP failure, invalid JSON and a string-valued Boolean.
- [ ] Inject a fake grader into the engine and assert exact arguments, persisted pass/fail states, failure count, error insertion and correct-note precedence. Run `PYTHONPATH=src python3 -m pytest -q tests/test_llm_grader.py tests/test_engine.py`. Acceptance requires the new tests and all four baseline tests to pass without credentials.

## C2 — Render the 07:00 daily push

**Goal** — Generate the scheduled digest text while respecting the queue's confirmation gate.

**Files** — Create `src/learning_agent/push.py` and `tests/test_push.py`.

**Interface compliance**

- Implement `render_daily_push(engine) -> str`. Use `engine.daily_plan()` for `follow_up` and `new_topic` and `engine.pending_queue()` for stored quiz questions. Rendering performs no persistent mutations. The 07:00 delivery time identifies the digest intended for the external scheduler. This task delivers the renderer defined in the Codex prompt.
- Keep the current `daily_plan` schema. M0 calls `next_to_push([])` on an empty queue, so its real empty-queue plan currently contains `new_topic=None`. Exercise a populated `new_topic` with a stub plan. Curriculum selection has no source in the frozen daily-plan call.

**Implementation and tests**

- [ ] Format a 07:00 header followed by follow-up rows in plan order, including each topic's stored self-test when present. If either the plan or the live queue indicates pending work, render only follow-up material. If the live queue is populated while the plan's follow-up list is empty, use queue order. Omit the quiz line for an empty question.
- [ ] With both sources empty, render the plan's new topic when present. Render a clear empty-state line when it is absent. Keep text generation independent of the CLI, API, grading provider, and clock.
- [ ] Use a real seeded engine to assert that Spring precedes JVM, both exact quiz questions are present, and the digest omits error-review and coding sections in follow-up mode. Use a stub with both follow-ups and a sentinel new topic to verify the sentinel is absent. Cover a queue item without a question.
- [ ] Test an empty queue with a supplied new-topic plan, and a real engine whose empty queue produces no candidate. Check that a real render leaves stored states unchanged. Run `PYTHONPATH=src python3 -m pytest -q tests/test_push.py`.

**Acceptance** — The seeded digest contains both follow-ups and self-tests. A new topic is rendered only with a clear queue and a supplied plan candidate.

## C3 — Review and archive errors after two consecutive passes

**Goal** — Persist the consecutive-correct review counter and remove mastered errors from active views. Cover explicit topic confirmation independently.

**Files** — Modify `src/learning_agent/engine.py` and `src/learning_agent/store.py`. Create `tests/test_error_review.py`. Reuse the existing database columns and `ErrorItem`.

**Interface compliance**

- Add `LearningEngine.review_error(source: str, passed: bool) -> None` and delegate to a new `Store.review_error(source: str, passed: bool) -> None`. Treat one review as applying to all currently active rows for that exact source because the existing schema can hold several errors for the same topic and the requested interface exposes only `source`. Each row advances from its own counter. An unknown or archived-only source is a no-op.
- Preserve `errors()` as active-only and `errors(include_archived=True)` as full history. Explicit confirmation remains a topic transition by itself. Reviews do not confirm topics, and quiz grading and explicit confirmation do not increment review streaks.

**Implementation and tests**

- [ ] Use one parameterized SQLite update in a transaction scoped to `source = ? AND archived = 0`. On a pass increment the streak and set `archived` when the incremented value reaches two. On a miss set the streak to zero. Compute both values from the stored row in the update to avoid a read/modify/write race.
- [ ] Test `pass → fail → pass → pass`. Assert active streaks of 1, 0 and 1 after the first three steps. After step four assert the row is absent from `errors()` and `daily_plan()["error_reviews"]`, and present in history with streak 2 and `archived=True`.
- [ ] Test duplicate active sources with different streaks, an unrelated active source, an archived row and an unknown source. Assert exact-source matching, independent increments and stable archived history. Reopen a temporary file database to verify persistence.
- [ ] Test `confirm_explicitly` for both `pushed_pending` and `needs_retry`, with another topic queued. Assert confirmation persists, the confirmed item leaves the queue, the remaining topic still gates new material, and the error book stays unchanged. Confirm the last remaining item and assert `next_to_push(["New"])` returns `"New"`.
- [ ] Run `PYTHONPATH=src python3 -m pytest -q tests/test_error_review.py tests/test_engine.py`.

**Acceptance** — Archiving survives reopening SQLite, misses break the streak, and confirmed topics leave the queue through the existing explicit path.

## A1 — FastAPI endpoints backed by seeded SQLite

**Goal** — Serve the four frozen endpoints and persist progress across requests and server restarts.

**Files** — Create `src/learning_agent/api.py` and `tests/test_api.py`. Modify `src/learning_agent/cli.py` to make the existing seed reader reusable with an explicit seed path while preserving `seed(store)` and the three existing CLI commands. Modify `pyproject.toml` to add HTTPX to the dev extra for FastAPI's test client.

**Interface compliance**

| Route | Request | Successful JSON and engine call |
| --- | --- | --- |
| `GET /api/plan` | None | Unwrapped `daily_plan()` dictionary with `follow_up`, `new_topic`, `error_reviews`, `coding` |
| `GET /api/queue` | None | Array of exactly `{"name": ..., "status": ...}` from `pending_queue()`, in engine order, using enum values |
| `POST /api/quiz` | `{"topic_name": "...", "answer": "..."}` | Exactly `{"passed": bool, "message": str}` from `grade_quiz(topic, answer)` |
| `POST /api/confirm` | `{"topic_name": "..."}` | Call `confirm_explicitly(topic)` and return HTTP 200 with `{"confirmed": true}` as the chosen acknowledgment for the unspecified response body |

**Implementation and tests**

- [ ] Export `app` for `uvicorn learning_agent.api:app`. Define `create_app(db_path, seed_path)` for tests and use module-level defaults with `LEARNING_AGENT_DB_PATH` and `LEARNING_AGENT_SEED_PATH` overrides. Resolve the default seed relative to the source checkout and set an explicit image path in A3. Seed during lifespan on an empty database using the CLI's seed reader. Parse and validate the complete seed before the first write. Initialize topics and problems as a single transaction so a partial startup can be retried. If needed, add an additive Store initialization method for batched inserts, reusing its row serialization and avoiding the existing per-row commits during the transaction. Put its test in `tests/test_api.py`.
- [ ] For each synchronous handler, bind a Store connection and engine to the handler's thread, close the connection in `finally` or via a closing context manager, and use an on-disk database shared across handlers. Keep `LearningEngine(store)` as the API default so the demo is deterministic even when model credentials are available. Use Pydantic bodies requiring the specified string fields. Resolve topics by exact name from `Store.topics()`, returning 404 for unknown topics and standard 422 for invalid bodies. Mutate topics only through the frozen engine methods.
- [ ] Test the exact seed queue and plan shape and values. Assert `new_topic=null`, empty `error_reviews`, and coding titles `Longest Substring Without Repeating Characters` and `Two Sum`. Submit `"会回滚"` for Spring, assert the exact baseline retry message, then submit `"不会回滚，因为没走代理"` and assert the exact success message. Check queue and plan after each write. Confirm JVM and assert the response and its removal from the queue.
- [ ] Cover unknown names and missing or non-string body fields, checking that stored state is unchanged. Recreate the app using the same temporary SQLite path and assert confirmed topics and the existing error history persist. Simulate an initialization write failure and verify a subsequent startup starts from a complete seed.
- [ ] Run `python3 -m pip install -e '.[api,dev]'` in the implementation environment, followed by `PYTHONPATH=src python3 -m pytest -q tests/test_api.py`.

**Acceptance** — Start Uvicorn using a disposable database, curl all four routes using A3's sequence, and verify the machine-readable statuses and responses. Restart with the same database and verify saved progress remains.

## A2 — Single-page Web dashboard

**Goal** — Show the pending queue, active error book, and coding ledger together using real SQLite data.

**Files** — Modify `src/learning_agent/api.py`. Create `src/learning_agent/dashboard.py` for server-rendered HTML, including scoped CSS, and `tests/test_dashboard.py`.

**Interface compliance**

- Serve `GET /` as UTF-8 HTML. Read `LearningEngine.pending_queue()`, `Store.errors()`, and `Store.problems()` using A1's database wiring. Expose the dashboard through the root document and keep the four contracted API routes unchanged.
- Map `needs_retry` to **需重答** and `pushed_pending` to **待确认**. Show coding titles with their ledger statuses, and error source, misconception, correct note, and streak for active errors. Provide a visible empty state for each empty section.

**Implementation and tests**

- [ ] Render three semantic sections with headings and a layout that fits a narrow viewport. Escape every dynamic value in HTML, including error text and topic/problem names. Use the standard library's HTML escaping and keep the view read-only.
- [ ] Test HTTP 200 and HTML content type. Assert the seed rows pair Spring Transaction with 需重答 and JVM GC with 待确认. Check the learned entry Reverse Linked List and both todo entries. Assert the initial empty error-book state, then submit a wrong answer through the quiz API, reload, and verify the resulting error row. Verify archived rows are excluded and a synthetic HTML-like store value is escaped in a test database.
- [ ] Run `PYTHONPATH=src python3 -m pytest -q tests/test_dashboard.py tests/test_api.py`. Inspect a fresh seeded page at desktop and narrow viewport widths.

**Acceptance** — One page shows all three sections and the correct distinct seed states. Reloading after an API write reflects SQLite state. Capture the initial seed view for A3's README demo.

## A3 — Docker image and reproducible API demo

**Goal** — Package the application and document a verified demo from a clean database.

**Files** — Create `Dockerfile`, `.dockerignore`, and `docs/api-dashboard.png` for the captured seed screenshot. Append the **API 演示** section to `README.md`.

**Interface compliance and implementation**

- [ ] Base the image on `python:3.11-slim`. Copy `pyproject.toml`, `src/` and `data/seed.json`, and install the package with its `api` extra so FastAPI and Uvicorn are present. Set `LEARNING_AGENT_SEED_PATH=/app/data/seed.json` and `LEARNING_AGENT_DB_PATH=/var/lib/learning-agent/learning_agent.db`. Create the database directory, document mounting a volume there, and start `uvicorn learning_agent.api:app --host 0.0.0.0 --port 8000` with an exec-form command. Exclude local databases and SQLite sidecars, caches, local environments, VCS internals and credential files from the build context.
- [ ] Document local installation and Uvicorn startup, the Docker build and run commands, dashboard URL, screenshot and fresh-database requirement. Document the optional grader's configuration for callers that explicitly inject it.
- [ ] Include the following curl commands in order and show the expected JSON next to each. Capture the screenshot before the POST requests so both pending seed states appear.

```sh
curl -fsS http://127.0.0.1:8000/api/plan
curl -fsS http://127.0.0.1:8000/api/queue
curl -fsS http://127.0.0.1:8000/api/quiz -H 'Content-Type: application/json' -d '{"topic_name":"Spring Transaction","answer":"不会回滚，因为没走代理"}'
curl -fsS http://127.0.0.1:8000/api/confirm -H 'Content-Type: application/json' -d '{"topic_name":"JVM GC"}'
```

The plan includes both topics in `follow_up`, `null` for `new_topic`, `[]` for `error_reviews`, and both exact coding titles from A1. The queue returns Spring Transaction with `needs_retry` followed by JVM GC with `pushed_pending`. The quiz returns `{"passed":true,"message":"confirmed"}` and confirmation returns `{"confirmed":true}`. A final queue GET returns `[]`.

**Tests and acceptance**

- [ ] Run `docker build -t learning-agent:demo .` and `docker run --rm -p 127.0.0.1:8000:8000 -v learning-agent-demo:/var/lib/learning-agent learning-agent:demo` with a fresh demo volume. Check the dashboard and all curl results above. Restart with that volume and verify the empty queue persists. Keep the smoke check manual because it requires a Docker daemon.
- [ ] If Docker is unavailable, record the actual build blocker and provide the supervisor's allowed equivalent local proof. Run the documented Uvicorn startup on a fresh SQLite path, capture the dashboard, execute the same curls, then restart against that path and repeat the queue check. Report Docker build status separately.
- [ ] Run the full suite. Verify the diff preserves `CONTRACT.md`, baseline tests and the four enum values. Report actual files, tests, curl output and build or local proof. Once A1–A3 are verified, commit them on `antigravity/a-group` with a message naming the completed work and push that branch for Muse's review, per the Antigravity task sheet. Apply any later `REWORK.md` from the same branch and rerun the affected checks before pushing again.
