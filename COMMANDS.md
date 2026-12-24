# PromiseKeeper Command Reference

Verified commands for this project. Each entry: what it does, why, and when to use it.

## Git

```bash
git check-ignore .env
```
Confirms `.env` is excluded by `.gitignore`. Run before any `git add .` — prevents committing secrets. Expected output: `.env`.

```bash
git remote -v
```
Shows push/fetch destinations. Verify it says `github.com`, not `bitbucket.org`, before first push of a repo. Empty output = no remote configured.

```bash
git push -u origin main --dry-run
```
Previews what would be pushed and to which URL, without sending. Use when unsure about the remote.

```bash
ssh -T git@github.com
```
Prints which GitHub account your SSH key authenticates as (e.g. `Hi ArunkumarPC!`). Use when multiple GitHub identities exist on the machine. HTTPS pushes use the credential manager instead.

```bash
git branch -M main && git push -u origin main
```
Renames local branch to GitHub's default `main`, pushes, and sets upstream tracking (`-u`), so later `git push`/`git pull` need no arguments.

## Compose lifecycle

```bash
docker compose up -d
```
Starts all services detached. Builds images that don't exist (e.g. `web` from Dockerfile). Use after pulling code changes or booting the project.

```bash
docker compose ps
```
Shows this project's containers, status, healthcheck state, and published ports. `Up (healthy)` = good. PORTS showing `5432/tcp` without `->` = exposed but NOT published (internal only).

```bash
docker compose stop / restart / down
```
`stop` halts containers, `restart` reboots them, `down` removes containers+network but KEEPS volumes. `down -v` also deletes volumes = all database data and downloaded models — never run without explicit intent.

```bash
docker compose logs --tail=50 <service>
```
Recent logs for db / ollama / web. First debugging tool when a container is unhealthy or a command hangs.

```bash
docker compose config --quiet
```
Validates compose.yaml syntax and env substitution. Prints nothing on success. Never paste full `docker compose config` output — it renders secrets from `.env`.

```bash
docker compose build web
```
Rebuilds the web image. Needed after changing `Dockerfile` or `requirements.txt`. Code-only changes don't need it — the `.:/app` volume mounts live source.

## Inside containers

```bash
docker compose exec <service> <command>
```
Runs a command inside an already-running container. `exec` = into the live container; `run` = new throwaway container (used once for `startproject` before the app existed).

```bash
docker compose exec db pg_isready -U promisekeeper -d promisekeeper
```
Checks Postgres accepts connections with our credentials. `accepting connections` = db usable.

```bash
docker compose exec ollama ollama list
```
Lists downloaded models with ID/size. Verify model presence and record IDs for reproducibility.

```bash
docker compose exec ollama ollama pull <model>
```
Downloads model weights into the `ollama_data` volume (~2 GB each). Persisted across `down`, deleted only by `down -v` or `ollama rm`.

```bash
docker compose exec ollama ollama run <model> --verbose "prompt"
```
One-shot inference with timing stats. `--verbose` prints eval rate (tokens/s) and durations — used for benchmarking. WARNING: `ollama run` thinking-model flags may not suppress reasoning; the API is authoritative.

```bash
docker compose exec ollama ollama ps
```
Shows the currently loaded model, processor, memory, and unload timer. Use when inference seems stuck — a "Stopping..." or missing model explains silence.

```bash
docker compose restart ollama
```
Clears queued/stuck inference. Learned 2026-12-24: killing the client does NOT cancel server-side generation — with OLLAMA_NUM_PARALLEL=1 a runaway task blocks every later request. Restart drops the queue.

## Calling the Ollama API (no curl in ollama image)

```bash
docker run --rm --network promisekeeper_default curlimages/curl:latest -s \
  http://ollama:11434/api/chat -d '{...}'
```
Throwaway curl container joined to the compose network. `--network promisekeeper_default` makes service names resolvable; inside it, `http://ollama:11434` reaches the ollama service (localhost would be itself). `--rm` self-deletes after.

Key API fields for our app: `think:false` (reasoning control), `format:"json"` (structured output), `options.num_predict` (HARD output cap — always set; unbounded generation once looped to the 4096 context limit and stalled the queue). Prefer `/api/chat` over `/api/generate` — it applies the model's chat template.

## Volumes & inspection

```bash
docker volume ls
docker volume inspect <name>
```
Lists named volumes; `inspect` shows `Mountpoint` = real host path. Our Docker uses a custom data-root (`/var/docker/volumes/`, not the default `/var/lib/docker/volumes/`). Directory is root-owned — `sudo ls` to browse, never edit (Postgres manages its files; touching them corrupts data).

```bash
docker stats --no-stream
```
One-shot CPU/RAM snapshot of all containers. Use to confirm a model is actively generating (high CPU) vs truly stuck (idle).

## Django workflow (always via `exec web`)

```bash
python manage.py check
```
Validates settings, app registration, common misconfig. Run after editing settings.py or INSTALLED_APPS.

```bash
python manage.py makemigrations
```
Generates migration files from model changes (writes `cases/migrations/NNNN_*.py`). Run after editing models.py, then commit the migration file.

Gotcha: changing a nullable field to non-nullable prompts for a one-off default — Django refuses to guess what fills NULLs in existing rows. For CharField the convention is `blank=True` (validation) WITHOUT `null=True` (avoids dual empty states NULL vs ''). Choose option 1, enter `''`. `null=True` is still correct on non-string fields (dates, integers, FKs).

```bash
python manage.py migrate
```
Applies migrations to Postgres. Explicit, never auto-run on container start — schema changes should be deliberate.

```bash
python manage.py createsuperuser
```
Creates a login account stored in Postgres `auth_user`. Needed for /admin and testing ownership (create a second, non-superuser account later for isolation tests).

```bash
python manage.py startapp <name>
```
Scaffolds a new app module (models/views/admin/migrations). Then: add `'<name>'` to INSTALLED_APPS and `sudo chown -R $USER:$USER <name>/` (container writes files as root through the mount).

```bash
python manage.py shell
```
Interactive Django ORM shell inside the container. Use to inspect rows (`Case.objects.filter(owner__username="x")`) and verify ownership filtering without writing views first.

## Housekeeping

```bash
sudo chown -R $USER:$USER <dir>
```
Fixes root-owned files created by container commands writing through the volume mount (startproject, startapp output). Needed once per generated file/dir.

```bash
grep -oE '^[A-Z_]+' .env
```
Lists env var NAMES without values — verifies required keys exist without exposing secrets.

## Safety reminders

- Never run `docker compose down -v` — deletes postgres_data and ollama_data volumes.
- Never paste `docker compose config` (non-quiet) output — it contains rendered secrets.
- Never edit files inside a volume mountpoint directly (`/var/docker/volumes/.../_data`).
- Before every commit: `git status` and confirm `.env` is absent.
