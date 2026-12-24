# PromiseKeeper Progress

Use this checklist alongside PROJECT_PLAN.md. Checked means verified or explicitly reported, not merely suggested. Last handoff: 2026-12-24.

## Session handoff

- Open this folder as the editor workspace: /home/arunkumar/Arun/Projects/PromiseKeeper.
- This is a separate Git repository from the sibling AI Project Lab project.
- User writes application code and runs commands. Assistant teaches/reviews; ask before making changes. Docker setup and these documents were explicitly authorized exceptions.
- Everything runs in Docker, including Python, Django, ML experiments and tests. No host Python installation required.
- Never read/share .env values or include private messages in commits/logs.
- No application code exists yet. Runtime infrastructure health verified 2026-12-24 (both services healthy, db accepting connections, persistence confirmed).
- Repo pushed to personal GitHub: github.com/ArunkumarPC/PromiseKeeper (main, HTTPS remote `origin`). Images bumped to postgres:17.12-bookworm and ollama/ollama:0.40.24 after patch review.

## 0. Decisions and basic setup

- [x] Choose PromiseKeeper as working name.
- [x] Choose local-only inference with no paid APIs.
- [x] Select CPU/16+ GB RAM target (user reported; exact hardware pending).
- [x] Select separate local user accounts tested in browser profiles.
- [x] Limit initial inputs to pasted text and TXT files.
- [x] Select Django, PostgreSQL and Ollama.
- [x] Inspect Laravel Compose reference; avoid copying its microservice/network complexity.
- [x] Create project folder and compose.yaml.
- [x] Add persistent database/model volumes and health checks.
- [x] Keep PostgreSQL/Ollama ports unpublished; disable Ollama cloud features.
- [x] Add .env.example and .gitignore.
- [x] Validate Compose syntax with non-secret process-only test password.
- [x] Verify missing password is rejected.
- [x] User creates local .env (reported; contents intentionally not inspected).
- [x] Initialize independent Git repository (.git directory observed).
- [x] Save project plan and progression checklist in this folder.
- [x] Confirm .env is ignored using git check-ignore .env.
- [x] Review supported image patch versions/security advisories before first pull.
- [x] Start infrastructure with docker compose up -d.
- [x] Confirm both services become healthy using docker compose ps.
- [x] Verify database readiness and Ollama server access inside containers.
- [x] Verify persistence across ordinary container restart; do not delete volumes.

## 1. Local model feasibility

- [x] Check exact CPU, RAM and free disk space without installing host dependencies. (i7-8650U 4c/8t AVX2, 16 GB RAM, 113 GB free)
- [x] Download a suitable quantized local model explicitly; initial candidate qwen3:4b. (Also pulled qwen2.5:3b-instruct; see note below.)
- [x] Run a small fictional conversation through the model.
- [x] Test schema-constrained extraction and unsupported/missing information. (format:"json" works; observed quote-mismatch and runaway-generation failure modes)
- [x] Measure cold/warm latency and memory at bounded context sizes. (~5-8 tok/s CPU; cold load ~5s; container ~4.7 GB RAM; throughput decays under sustained load)
- [x] Record model version/digest and settings; agree acceptable latency/input limits. (qwen2.5:3b-instruct 357c53fb659c chosen as working candidate; qwen3:4b 359d7dd4bcda kept for comparison; ~20s/job acceptable)

Model decision note: qwen3:4b reasoning could not be suppressed (--think=false, /no_think, think:false on /api/generate and /api/chat all failed) and once looped to the 4096 context limit, stalling the serialized queue. qwen2.5:3b-instruct produces bounded JSON via /api/chat + format:"json" + explicit "find ALL" prompts. App must always set num_predict and verify quotes against source text.

## 2. Python/Django foundation — user types code

- [ ] Create Python Dockerfile with explicit base version and dependencies.
- [ ] Add dependency lock and development source mount.
- [ ] Scaffold Django using a Docker command, not host Python.
- [ ] Add web Compose service; publish only on 127.0.0.1.
- [ ] Configure PostgreSQL via environment and protect Django secrets.
- [ ] Run initial migrations explicitly inside Docker.
- [ ] Implement login/logout and local account provisioning.
- [ ] Create owner-scoped cases and source text storage.
- [ ] Implement paste/TXT validation and escaped source viewer.
- [ ] Add manual commitment creation/editing and completion.
- [ ] Add confirmed deadline and due/overdue views.
- [ ] Add owner-scoped export and deletion.
- [ ] Test two users cannot access one another's records.

## 3. Learn classical ML and evaluation

- [ ] Create fictional labeled support-thread dataset and annotation rules.
- [ ] Include negative, conditional, estimated and ambiguous examples.
- [ ] Split by thread/scenario family; freeze held-out evaluation set.
- [ ] Implement rule-based baseline.
- [ ] Train TF-IDF plus logistic regression inside Docker.
- [ ] Measure precision, recall, F1 and inspect errors/leakage.
- [ ] Explain features, training, loss, regularization and generalization.

## 4. Local AI extraction

- [ ] Define typed proposal schema with source evidence and ambiguity flags.
- [ ] Implement Ollama adapter and deterministic fake for tests.
- [ ] Implement long-thread chunking, stable spans and overlap deduplication.
- [ ] Verify evidence against original text; reject fabricated citations.
- [ ] Add durable database queue, atomic claiming and bounded retries/timeouts.
- [ ] Add worker Compose service using same image as web.
- [ ] Limit to one inference job and bound per-user queued work.
- [ ] Add queued/running/succeeded/failed UI states.
- [ ] Build accept/edit/dismiss review interface.
- [ ] Version prompts, schemas and model settings.
- [ ] Run fixed held-out evaluation separately from deterministic tests.

## 5. Follow-through workflow

- [ ] Preserve original deadline wording and unknown dates.
- [ ] Resolve relative dates only with explicit message anchors/timezone.
- [ ] Test ambiguous dates, business days, conditions and revised promises.
- [ ] Separate review status from fulfillment status.
- [ ] Add revision history and source-linked case timeline.
- [ ] Generate editable follow-up drafts from accepted facts only.
- [ ] Keep sending manual; no inbox or email integration.

## 6. Reliability and local release

- [ ] Add lint/format checks and document verified Docker commands.
- [ ] Run Django checks, migration checks and tests inside Docker.
- [ ] Test ownership on evidence, jobs, drafts, exports and all case endpoints.
- [ ] Test CSRF, escaped HTML and upload/input limits.
- [ ] Test model offline/unavailable, invalid output, timeout and worker crash recovery.
- [ ] Profile serialized submissions from multiple users.
- [ ] Verify ordinary operation without outbound access after setup downloads.
- [ ] Test backup/restore using disposable data and record retention limits.
- [ ] Complete two-browser end-to-end acceptance walkthrough.
- [ ] Create a reviewed commit excluding .env and private data; push only if requested.

## 7. Optional advanced learning

- [ ] Implement a small PyTorch classifier on CPU; compare to logistic regression.
- [ ] Learn embeddings, gradients, backpropagation and attention through small experiments.
- [ ] Benchmark lexical versus local embedding retrieval for a real product need.
- [ ] Add source-grounded questions only if evaluation justifies them.
- [ ] Consider OCR/multilingual support only after validating demand.

## Resume here

Next: section 2 — Python/Django foundation. User creates a pinned Python Dockerfile and requirements, scaffolds Django inside Docker, and adds the web service (publish 127.0.0.1 only). Everything runs through Compose; no host Python.

```bash
docker compose up -d
docker compose ps
```

If a container fails:

```bash
docker compose logs --tail=50 db ollama
```

Share only sanitized output. Do not paste .env or rendered docker compose config output, which can contain passwords. Use docker compose config --quiet for syntax validation. Do not run docker compose down -v: it deletes persistent project volumes.
