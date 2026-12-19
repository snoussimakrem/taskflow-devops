import json
import os
import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="TaskFlow", version="1.0")
DB = os.getenv("TASK_DB", "tasks.db")
stats = dict(requests=0, errors=0, rejected=0, seconds=0.0, retries=0)


def connect():
    db = sqlite3.connect(DB, isolation_level=None)
    db.row_factory = sqlite3.Row
    return db


with closing(connect()) as db:
    db.executescript("""
    CREATE TABLE IF NOT EXISTS tasks(
      id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, done INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS receipts(
      key TEXT PRIMARY KEY, title TEXT NOT NULL, task_id INTEGER NOT NULL);
    """)


class Task(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    title: str = Field(min_length=1, max_length=120)


class Status(BaseModel):
    model_config = ConfigDict(extra="forbid")
    done: bool = Field(strict=True)


@app.middleware("http")
async def observe(request, call_next):
    started = time.perf_counter()
    trace = uuid.uuid4().hex
    failure = None
    try:
        response = await call_next(request)
    except Exception as exc:
        failure = type(exc).__name__
        response = PlainTextResponse("Internal error", status_code=500)
    elapsed = time.perf_counter() - started
    code = response.status_code
    route = getattr(request.scope.get("route"), "path", "unknown")
    if route not in ("/metrics", "/health"):
        stats["requests"] += 1
        stats["seconds"] += elapsed
        stats["errors"] += int(code >= 500)
        stats["rejected"] += int(400 <= code < 500)
    response.headers["X-Request-ID"] = trace
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    print(json.dumps(dict(trace=trace, route=route, method=request.method,
                          status=code, ms=round(elapsed * 1000, 3), error=failure)), flush=True)
    return response


@app.get("/")
def dashboard():
    return FileResponse(Path(__file__).with_name("dashboard.html"))


@app.get("/health")
def health():
    with closing(connect()) as db:
        db.execute("SELECT id FROM tasks LIMIT 1")
    return {"status": "ok"}


@app.get("/metrics", response_class=PlainTextResponse)
async def metrics():
    return "".join(f"# TYPE taskflow_{k}_total counter\ntaskflow_{k}_total {v}\n"
                   for k, v in stats.items())


@app.get("/tasks")
def tasks():
    with closing(connect()) as db:
        return [dict(row) for row in db.execute("SELECT * FROM tasks ORDER BY id DESC")]


@app.post("/tasks", status_code=201)
def create(task: Task, response: Response,
           idempotency_key: str | None = Header(None, min_length=1, max_length=80)):
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if idempotency_key:
            old = db.execute("SELECT * FROM receipts WHERE key=?", (idempotency_key,)).fetchone()
            if old:
                if old["title"] != task.title:
                    raise HTTPException(409, "Key used for another title")
                response.status_code = 200
                stats["retries"] += 1
                return {"id": old["task_id"]}
        new = db.execute("INSERT INTO tasks(title) VALUES (?)", (task.title,)).lastrowid
        if idempotency_key:
            db.execute("INSERT INTO receipts VALUES (?,?,?)", (idempotency_key, task.title, new))
        return {"id": new}


@app.patch("/tasks/{task_id}")
def update(task_id: int, status: Status):
    with closing(connect()) as db:
        if not db.execute("UPDATE tasks SET done=? WHERE id=?", (status.done, task_id)).rowcount:
            raise HTTPException(404, "Missing task")
    return {"id": task_id, "done": status.done}


@app.delete("/tasks/{task_id}", status_code=204)
def delete(task_id: int):
    with closing(connect()) as db:
        if not db.execute("DELETE FROM tasks WHERE id=?", (task_id,)).rowcount:
            raise HTTPException(404, "Missing task")
    return Response(status_code=204)
