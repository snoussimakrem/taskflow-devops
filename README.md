# TaskFlow | Makrem Snoussi

Local FastAPI task tracker. Use a fresh folder and Python 3.12 with venv. Run one of these from this folder.

- Quick demo on Linux or WSL — `bash demo.sh`. For a busy port use `PORT=8010 bash demo.sh`.
- Docker with Compose v2 — `docker compose up --build -d --wait`. Inspect with `docker compose logs api`. Stop with `docker compose down`. The named volume persists.
- Docker alone — `docker build -t taskflow:demo .` then `docker run --rm -p 127.0.0.1:8000:8000 -v taskflow-data:/data taskflow:demo`.
- Kubernetes with Docker, kind and kubectl — stop Compose first, then run `bash kind.sh`. It builds, loads and forwards the Service. Check `kubectl --context kind-taskflow get pods,svc,pvc`. Ctrl+C closes the tunnel. Deleting the dedicated cluster with `kind delete cluster --name taskflow` also deletes its data.

For the timed presentation, run `python3 present.py` in a second terminal while the API is running. Speaker notes and Q&A are in docs/Presentation.md.

Open http://127.0.0.1:8000 and add a task. Click **Replay last POST**. Watch the retry count increase without a second row. Explore /docs, /health and /metrics. This is a local classroom demo with no authentication. Keep it on loopback. Use dummy titles only.

## API walkthrough

On a fresh database, the first ID is 1. Substitute the returned ID if different.

```bash
url=http://127.0.0.1:8000
curl -i "$url/tasks" -H 'Content-Type: application/json' -H 'Idempotency-Key: run-1' -d '{"title":"Check logs"}'
curl "$url/tasks"
curl -X PATCH "$url/tasks/1" -H 'Content-Type: application/json' -d '{"done":true}'
curl -i -X DELETE "$url/tasks/1"
```

The optional key is global to this database. A retry returns the original creation receipt even after deletion. A different title with the same key returns 409. Use a fresh key for a new task. The receipt table retains titles indefinitely. For a shared service add authentication, per-user keys, expiration and a data retention policy.

## Verify in a second terminal

After starting demo.sh, open a new terminal in this folder.

```bash
source .venv/bin/activate
pip install httpx==0.28.1 bandit==1.9.4
python -m unittest -v
bandit app.py
python dast.py 8000
```

Tests use a temporary database. The local runtime probes check response codes, headers and traceback leakage. They generate expected 4xx responses. See evidence/ for the local run. Search live.jsonl for a request ID from dast.txt or the dashboard. Counters are per process and reset on restart. JSON logs include health and metrics calls while counters exclude them.

## GitHub submission

From a fresh extracted copy outside another repository, configure Git name/email and sign in with GitHub CLI (`gh auth login`, allow workflow writes). Run `bash github.sh` once. It creates a new **private** taskflow-devops repo, four issues and four stacked PRs. Only run if you want those GitHub changes. If interrupted, check the existing branches and PRs before retrying.

Invite your classmate and instructor. Exchange reviews before merging. Give specific feedback on your classmate’s PR with the reproduction steps, impact and an actionable fix. Keep the link to your own review. Merge api first using a merge commit. Retarget deploy to main, merge it, then repeat for pipeline and documentation. Keep parent branches until retargeted. Confirm all four issues close. Early branches have no workflow until pipeline lands.

Actions runs tests, Bandit, Compose, a temporary kind deployment and runtime probes. Successful main runs publish the tested image to ghcr.io/<lowercase-owner>/taskflow-devops:<commit-sha>. Check Actions for the exact tag and download the evidence artifact. Grant the evaluator access to the private package. The runner cluster disappears after the job. Use kind.sh for a persistent local demo.

Before submission attach the repo URL, review link, successful Actions run, GHCR tag, cluster output and scan evidence. The report and timed live presentation are in docs/.
