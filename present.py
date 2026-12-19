"""Run with python present.py [port] while the API is running."""
import json
import sys
import uuid
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

root = Path(__file__).resolve().parent
base = "http://127.0.0.1:" + str(int(sys.argv[1]) if len(sys.argv)>1 else 8000)
key = uuid.uuid4().hex
title = "Review release " + key[:6]

def step(time, heading):
    input("\nEnter to continue… ")
    print("\n" + time + "   " + heading + "\n")

def call(method, path, body=None):
    data = json.dumps(body).encode() if body else None
    headers = {"Idempotency-Key":key,"Content-Type":"application/json"}
    try:
        r=urlopen(Request(base+path,data,headers,method=method),timeout=5)
    except HTTPError as exc:
        r=exc
    with r:
        raw=r.read().decode()
        print(method,path,"→",r.status,"   Request ID",r.headers.get("X-Request-ID"))
        print(raw[:500])
        return json.loads(raw) if raw and path!="/metrics" else None

print("TASKFLOW    /    Makrem Snoussi    /    ENICarthage")
print("What happens if a client loses the response after the server saves a task?")
call("GET","/health")
step("01:00","Create a task")
first=call("POST","/tasks",{"title":title})
step("02:00","Replay the original request")
again=call("POST","/tasks",{"title":title})
assert first==again
print("Same receipt. Open",base,"and refresh to see the task.")
step("03:00","Reuse the key with a different title")
call("POST","/tasks",{"title":"Another task"})
step("04:00","Complete the task and inspect the counters")
path="/tasks/"+str(first["id"])
call("PATCH",path,{"done":True})
call("GET","/metrics")
step("05:00","Local scan evidence")
for name in ("bandit.txt","dast.txt"):
    print((root/"evidence"/name).read_text()[:700])
step("06:00","Delivery workflow")
for line in (root/".github/workflows/delivery.yml").read_text().splitlines():
    if "- name:" in line: print(line.strip()[8:])
print("Show the Actions run and GHCR tag if available.")
step("07:00","Kubernetes storage and recovery")
print("One replica, one volume. During an update the old pod stops first.")
print("kubectl --context kind-taskflow get pods,svc,pvc")
call("DELETE",path)
step("08:00","Questions")
print("What would change if several users shared the service?")
