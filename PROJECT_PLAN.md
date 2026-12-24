# PromiseKeeper

A local-first AI assistant that turns customer-support conversations into evidence-linked commitments, deadlines, and follow-up drafts.

## Working agreement for future sessions

- The user is a developer learning AI by building a meaningful product.
- Act as a teacher, reviewer, and debugging partner: explain small steps, suggest code/commands, and let the user type and execute them.
- Do not write application code, edit project configuration, install packages, or run state-changing commands without specific permission.
- A limited exception authorized the initial Docker configuration. The user also explicitly authorized these plan/progress documents. Neither exception grants general implementation permission.
- All Python and project dependencies must run inside Docker. Do not require host Python, Django, PostgreSQL, or Ollama installations.
- Do not read or expose .env contents. Do not commit secrets or private conversations.
- Update documentation/checklists only with permission; mark tasks complete only after verification.

## Constraints

- Existing CPU machine with at least 16 GB RAM; exact CPU and available memory still need checking.
- No paid APIs, cloud inference, or subscription dependencies. Initial image/model downloads require internet; normal use should work locally afterward.
- Existing hardware, electricity, disk space, and connectivity are not literally free.
- Localhost access with independent accounts tested through different browsers/profiles. Public hosting is not in scope.
- Initial inputs: pasted text and bounded UTF-8 TXT files.
- Working name: PromiseKeeper; trademark/domain availability unverified.

## MVP workflow

1. Log in and create a user-owned support case.
2. Paste or upload a conversation, supplying message dates/timezone when known.
3. Extract proposed commitments: actor, action, conditions, original deadline wording, and source evidence.
4. Review, accept, correct, dismiss, or manually create commitments.
5. Track open commitments, confirmed deadlines, and manually confirmed completion.
6. Generate an editable follow-up draft using accepted facts; copy/send manually outside the app.
7. Export or delete a case and its derived records.

A model suggestion is not a confirmed fact. Preserve uncertainty, distinguish estimates from promises, and never invent dates or imply that a refund arrived simply because a deadline passed.

## Architecture

A modular Django application, not feature-level microservices:

```text
Browser -> web (Django) -> PostgreSQL
                              ^
                              |
                     worker (same Python image) -> Ollama
```

- Django server-rendered UI, built-in authentication, sessions, CSRF, forms, ORM and migrations.
- PostgreSQL stores cases, source text, commitments, extraction runs and a durable job queue.
- A separate Django worker claims database jobs atomically; one inference job at a time, bounded retries/timeouts and crash recovery. No Redis/Celery initially.
- Ollama serves a local model. Quantized Qwen3 4B is a benchmark candidate, not a guaranteed final choice.
- Future web/worker containers share a Docker-built Python environment and development source mount. User runs scaffolding, tests and migrations through Compose.
- Publish only the future web service on 127.0.0.1. No published database or Ollama ports. Use db:5432 and ollama:11434 between containers.
- Locally served assets; no external fonts, CDNs, analytics or cloud fallback.

## Domain model

```text
auth_user                          Django built-in login
   │ 1
   │ n                             owner scoping = the privacy boundary
   ▼
Case                               "Refund dispute with Acme"
   │ owner -> auth_user            every query filtered by request.user
   │ title, created_at, updated_at
   │
   ├──n SourceDocument             pasted/TXT conversation (untrusted input)
   │      case -> Case
   │      content (TextField)
   │      original_filename        null if pasted
   │      known message date/tz    optional anchors for date resolution
   │
   ├──n Commitment
   │      case -> Case
   │      source_document -> SourceDocument
   │      actor, action
   │      condition_text           "if it does not arrive by Monday"
   │      original_deadline_wording preserved verbatim
   │      resolved_deadline        nullable DATE, only with known anchor
   │      evidence_quote           verbatim span from source
   │      review_status            proposed / accepted / dismissed
   │      fulfillment_status       open / done (separate from review)
   │      origin                   manual vs ai-proposed
   │
   ├──n ExtractionJob              durable queue for AI runs (section 4)
   │      case -> Case
   │      status: queued / running / succeeded / failed
   │      model_name, prompt_version, schema_version
   │      error, retry_count, timestamps
   │
   └──n FollowUpDraft              editable draft from accepted facts
          case -> Case
          body edited by user; never auto-sent
```

Core invariant: model suggestions are not facts. review_status and fulfillment_status stay separate; a passed deadline never auto-marks a commitment complete.

## Usage flow and roles

### Actors

- **Case owner (human user):** a person with a local account who tracks commitments made to them by customer-support agents. Multiple accounts exist for testing isolation, but real use is single-owner per account. Roles inside the app are intentionally flat: every account can do everything to its own data and nothing to anyone else's. No admin-facing user management beyond Django admin for the developer.
- **Support agent (external, never a login):** the other party in pasted conversations. Exists only as text attributed in SourceDocuments and as Commitment.actor. No account, no access.
- **Web service (system actor):** serves pages, enforces ownership, queues extraction jobs, renders drafts. Never calls Ollama synchronously on the request path.
- **Worker service (system actor, section 4):** claims queued ExtractionJobs one at a time, calls Ollama, validates output, stores proposed commitments for human review.
- **Ollama (system actor):** local inference. Receives conversation text only inside extraction prompts; no tools, no browsing, no access to other cases.

### End-to-end flow

```text
signup/login (local accounts only, no public registration)
  -> create Case (title)
  -> paste text or upload bounded UTF-8 TXT -> SourceDocument saved
  -> optionally supply known message dates + timezone
  -> [MVP] manually create Commitments while reviewing the source
  -> [sec 4] or request extraction -> job queued -> worker runs model
       -> proposed commitments appear for review
  -> review queue: accept / edit / dismiss each proposal
       (evidence quote must verify against source before accept)
  -> accepted commitments: confirm a deadline when wording + anchors allow,
     otherwise keep original wording with unresolved date
  -> dashboard: open commitments, due soon, overdue (confirmed deadlines only)
  -> mark commitments done manually when the agent actually delivers
  -> generate FollowUpDraft from accepted facts -> edit -> copy out manually
  -> export case (JSON) or delete case (cascades to all derived records)
```

### Explicit non-goals in the flow

- No automatic sending, inbox reading, scraping, or notifications to the agent.
- No public/multi-tenant features: no sharing between accounts, no admin impersonation in app views.
- No automatic deadline inference: relative dates resolve only with user-supplied message date + timezone.
- No auto-completion: deadlines passing never change fulfillment_status.

Section 2 build order: Case model -> SourceDocument model + paste/TXT validation -> owner-scoped case views -> manual commitments -> due/overdue views -> export/delete -> two-user isolation test.

## Existing infrastructure

- compose.yaml: postgres:17.7-bookworm and ollama/ollama:0.40.23; named volumes, health checks and no published ports.
- Ollama cloud features disabled; request concurrency and loaded-model count limited to one; default context 4096 tokens.
- .env.example: non-secret defaults and blank required database password.
- .gitignore: excludes .env, Python caches, private datasets, exports and model files.
- User created .env and initialized a separate Git repository here.
- Compose syntax validated with a process-only placeholder password; missing password correctly rejected.
- Container startup, image availability at pull time, runtime health, persistence and inference have not been verified.
- Image tags are explicit but not immutable digest pins. Review current supported patch releases/security advisories before first pull; the database tag was selected from a verified release but is not claimed to be the newest patch.
- No Python Dockerfile, application, worker or AI model has been created/downloaded by the assistant.

## Build and learning roadmap

### 1. Infrastructure and feasibility

Start and inspect the existing services, verify persistence without deleting volumes, and benchmark a local model. Record hardware, model digest, quantization, context, cold/warm latency and memory. Do not promise interactive CPU speed before measurement.

Learn containers versus images, volumes/networking, tokens, parameters, quantization, inference versus training, and context windows.

### 2. Useful application without AI

User creates a Python Dockerfile and pinned dependencies, scaffolds Django inside Docker, and adds the web service. Implement authentication, owner-scoped case CRUD, source viewer, TXT validation, manual commitments, due views, export and deletion.

Keep the application useful when the model is unavailable. Do not run arbitrary migrations automatically on every container startup.

### 3. Dataset and classical ML baseline

Create fictional labeled support threads with explicit/conditional promises, estimates, negatives, revised deadlines, multiple actors and missing dates. Split by scenario/thread family to avoid leakage. Keep a frozen held-out set separate from prompt/model tuning.

Compare rules with TF-IDF plus logistic regression using scikit-learn inside Docker. Examine precision, recall, F1, class imbalance and error cases. This is a learning baseline, not a mandatory filter that can silently hide commitments from the LLM. Synthetic evaluation does not establish real-world generalization.

Learn features, supervised training, loss, regularization and overfitting.

### 4. Evidence-linked extraction

Add a local model adapter, Pydantic schemas, serialized database jobs, worker service and human-review UI. Split long inputs at message boundaries with overlap and stable original-text span mappings. Deduplicate overlapping proposals.

Validate structured output and verify evidence quotes against original source text. Valid JSON is not factual accuracy; valid quotations do not establish correct interpretation. Reject unsupported citations and retain review of semantics.

Store prompt/schema/model versions. Do not treat model-generated confidence as a calibrated probability. User corrections do not silently become training data.

Learn transformer concepts, prompting, structured generation, hallucinations, grounding and evaluation.

### 5. Follow-through

Implement revision history, linked revised promises, case timelines, confirmed deadline handling and editable follow-up drafts. Keep proposal-review state separate from fulfillment state. Compute overdue only for open commitments with confirmed deadlines.

Preserve original deadline wording. Resolve relative dates only with a known message date/timezone; never substitute upload time. Ambiguous numeric dates and business-day calendars remain unresolved until clarified. Store date-only deadlines as dates.

### 6. Hardening

Test ownership isolation, escaped rendering, CSRF, size/context limits, queue bounds, model errors, timeouts and crash recovery. Verify offline use after setup. Practice backup/restore with a disposable database, not destructive changes to real data.

### 7. Optional deeper AI

Build a small PyTorch text classifier on CPU to understand embeddings, gradients and backpropagation. Compare with the classical baseline. Later compare lexical retrieval with small local embedding models for within-case search; add RAG only if it improves a measured task. Retrieval must enforce user ownership.

LLM fine-tuning, OCR, speech, reinforcement learning and training a production LLM from scratch are not MVP requirements. This project cannot naturally cover all AI fields.

## Privacy and safety

- Scope every case, source, commitment, job, draft and export to its owner.
- Treat conversation text as untrusted data; extraction receives no browsing, email or system-execution tools.
- No automatic sending, inbox access, scraping or public registration in the initial release.
- No plaintext conversation/prompt logging or telemetry by default.
- Reject invalid encodings and oversized inputs; escape rendered text.
- Use bounded queue sizes and output limits in addition to context limits.
- Local accounts do not protect against a machine administrator. Recommend OS disk encryption without claiming application-level at-rest encryption.
- Case deletion includes derived records; backup retention is separate.
- Never run docker compose down -v or otherwise delete persistent data without explicit approval for that operation.

## Verification strategy

- Infrastructure: Compose syntax, expected password failure, actual service health and runtime connectivity.
- Django: checks, migration consistency and test suite inside Docker; configure lint/format checks after dependencies exist.
- Security: two-account tests across all object endpoints, jobs, evidence and exports.
- Extraction: empty/no-promise inputs, estimates, conditions, multiple actors, duplicate quotes, revised promises, uncertain dates and fabricated evidence.
- Reliability: unavailable model, malformed responses, timeout, duplicate jobs and worker restart recovery.
- Evaluation: held-out commitment precision/recall/F1, evidence validity, date accuracy only on resolvable examples, ambiguity handling, latency and memory. Set acceptance thresholds before evaluating the frozen test set.
- Separate deterministic fake-model tests from explicit real-model experiments.

## Next action

The user starts infrastructure and shares sanitized status output. See PROGRESS.md. Do not infer that containers are running merely because configuration exists.
