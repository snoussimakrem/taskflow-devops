# TaskFlow

**Makrem Snoussi · ENICarthage · DevOps project 2026–2027**

TaskFlow is a FastAPI task tracker with a browser dashboard and a SQLite database. Create, list, complete and delete tasks. Replay a creation request to see how the API prevents duplicates when a client loses a response.

[Quick start](#quick-start) · [API examples](#api-examples) · [Docker](#docker) · [Kubernetes](#kubernetes) · [Tests and scans](#tests-and-scans) · [Release evidence](#release-evidence)

## Quick start

Use Bash on Linux or WSL with Git, Python 3.12, venv and curl. You need repository access to clone this private project. Run all commands from the repository root after cloning.

```bash
git clone https://github.com/snoussimakrem/taskflow-devops.git
cd taskflow-devops
PORT=8010 bash demo.sh
```

The script creates `.venv`, installs [requirements.txt](requirements.txt) and starts Uvicorn. Keep this terminal open. In a second terminal, enter the repository directory and check the database connection.

```bash
curl -fsS http://127.0.0.1:8010/health
```

Expect `{"status":"ok"}`. Open the [dashboard](http://127.0.0.1:8010/), add a task and click **Replay last POST**. The retry counter should increase while the list keeps one copy of that task. Explore the [interactive API docs](http://127.0.0.1:8010/docs) or [raw metrics](http://127.0.0.1:8010/metrics).

Stop the local server with Ctrl+C. The default database is `tasks.db`. Set `TASK_DB` to use another writable file. The service has no authentication. Keep it on loopback and use sample data.

## API examples

The examples use port 8010. Set `BASE=http://127.0.0.1:8011` instead for the Kubernetes tunnel. This Bash session creates a unique key, captures the returned ID and deletes only the task it created.

```bash
BASE=http://127.0.0.1:8010
KEY=$(python3 -c 'import uuid; print(uuid.uuid4())')
taskflow_create_demo_task() {
  curl -fsS "$BASE/tasks" -H 'Content-Type: application/json' \
    -H "Idempotency-Key: $KEY" -d '{"title":"Review deployment"}'
}
created=$(taskflow_create_demo_task)
echo "$created"
id=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])' <<< "$created")
taskflow_create_demo_task                       # Same ID on replay
echo
curl -i "$BASE/tasks"
curl -i -X PATCH "$BASE/tasks/$id" -H 'Content-Type: application/json' -d '{"done":true}'
curl -i -X DELETE "$BASE/tasks/$id"
```

| Request | Expected result |
| --- | --- |
| `POST /tasks` | 201 for a new task, 200 for a matching replay, 409 for a reused key with a different title |
| `GET /tasks` | 200 with the newest task first |
| `PATCH /tasks/{id}` | 200 with the updated completion flag, 404 if missing |
| `DELETE /tasks/{id}` | 204 with no body, 404 if missing |

Titles must contain 1–120 characters after trimming. Invalid input returns 422. The optional `Idempotency-Key` identifies one operation across retries. SQLite records the receipt and task in a single write transaction. Receipts retain titles and IDs even after deletion, so retries cannot recreate deleted tasks. Use a new key for a new operation.

## Docker

Choose one launch method at a time. Stop the quick-start server before reusing port 8010.

### Docker Compose

With Docker Engine and the Compose plugin running, use the default host port 8000.

```bash
docker compose up --build -d --wait
docker compose ps
curl -fsS http://127.0.0.1:8000/health
docker compose logs --tail 10 api
```

If port 8000 is occupied, use the following local configuration instead. It changes only the host port and leaves the tracked Compose file intact.

```bash
docker compose down
sed 's/127.0.0.1:8000:8000/127.0.0.1:8010:8000/' compose.yaml | docker compose -f - up --build -d --wait
curl -fsS http://127.0.0.1:8010/health
```

Run `docker compose down` to stop the service. The named volume keeps the database between runs.

### Docker CLI

Build from the [Dockerfile](Dockerfile) or use the published image below. The container runs as UID 10001 and writes SQLite data under `/data`.

```bash
docker build -t taskflow:demo .
docker run --rm -p 127.0.0.1:8010:8000 -v taskflow-data:/data taskflow:demo
```

### Published image

With package read access and Docker authenticated to GHCR, pull the image from the verified release.

```bash
IMAGE=ghcr.io/snoussimakrem/taskflow-devops:aebc0d4a7770a204b5b345c5e75258113cfe8790
docker pull "$IMAGE"
docker run --rm -p 127.0.0.1:8010:8000 -v taskflow-data:/data "$IMAGE"
```

## Kubernetes

Install Docker, kind and kubectl. Start Docker and run the following command in the project directory.

```bash
PORT=8011 bash kind.sh
```

The [deployment script](kind.sh) creates or reuses the local `taskflow` cluster, builds and loads the image, applies [k8s.yaml](k8s.yaml) and opens a port forward. Leave that terminal running. In another terminal, verify the resources and response.

```bash
kubectl --context kind-taskflow get nodes
kubectl --context kind-taskflow get deployment,pods,svc,pvc
curl -fsS http://127.0.0.1:8011/health
```

Expect a Ready node, one available replica, a Running pod and a Bound 1 GiB claim. The [TaskFlow dashboard on Kubernetes](http://127.0.0.1:8011/) uses its own database. The Service routes port 80 to container port 8000. Readiness and liveness probes call `/health`. A single replica and the Recreate strategy avoid overlapping writers during updates, at the cost of brief downtime.

Ctrl+C closes the tunnel. To reopen it, run `kubectl --context kind-taskflow port-forward service/taskflow 8011:80`. Deleting the kind cluster also removes its local data.

## Observability

With the tunnel running, match the response header to its JSON log entry.

```bash
curl -fsS http://127.0.0.1:8011/metrics
trace=$(curl -fsS -D - -o /dev/null http://127.0.0.1:8011/tasks | awk 'tolower($1)=="x-request-id:" {print $2}' | tr -d '\r')
echo "$trace"
test -n "$trace" && kubectl --context kind-taskflow logs deployment/taskflow | grep -F "$trace"
```

Each HTTP attempt gets a fresh `X-Request-ID`. The matching `trace` field identifies its route, method, status, elapsed milliseconds and any exception type. Illustrative log entry with a sample request ID.

```json
{"trace":"fb388e4874bd4e9db1826252583b4bc5","route":"/tasks","method":"GET","status":200,"ms":4.998,"error":null}
```

The dashboard refreshes every two seconds. It shows request count, mean processing time, 4xx and 5xx responses, and matched retries. Health and metrics reads appear in logs but do not increment counters. Counters reset on process restart.

## Tests and scans

Use a second terminal in the repository root. Keep the Kubernetes tunnel open for the runtime scan, or change the last argument to your running service's port.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt httpx==0.28.1 bandit==1.9.4
awk 'END {print NR " backend lines"; exit (NR >= 150)}' app.py
python -m unittest -v
bandit app.py
python dast.py 8011
```

| Check | Recorded result for the course release |
| --- | --- |
| Backend size | 125 physical lines, below the 150-line limit |
| [Automated tests](test_api.py) | Four passed. Eight simultaneous requests with one key produced one creation and seven matching receipts. |
| Static analysis | Bandit reported no findings in `app.py`. |
| [Runtime checks](dast.py) | Nine probes passed. They check status codes, two response headers and absence of Python tracebacks. Expected 404, 405 and 422 responses count as passes. |

## Release evidence

The [GitHub Actions workflow](.github/workflows/delivery.yml) checks the line count, runs the tests and Bandit, builds the Compose image, deploys that image to a temporary kind cluster and runs the HTTP probes. The **evidence** artifact contains test output, scan reports, logs, metrics and cluster status while retained by GitHub.

On main, the publish job loads the verified image archive and pushes a commit-tagged image to GHCR. The registry accepted the release after a retry of the failed publication job.

- [Successful workflow run 50543872660](https://github.com/snoussimakrem/taskflow-devops/actions/runs/50543872660)
- [Publication log](https://github.com/snoussimakrem/taskflow-devops/actions/runs/50543872660/job/155958355086)
- Manifest digest `sha256:be2fe1df13b948d94e1c2631d3f235a3b38ee4c889e9c535f678acef30b859f5`
- [Project issues](https://github.com/snoussimakrem/taskflow-devops/issues?q=is%3Aissue) and [pull requests](https://github.com/snoussimakrem/taskflow-devops/pulls?q=is%3Apr)
