# TaskFlow live presentation | 8 minutes + 2 minutes of questions

Start the API before presenting. In a second terminal, run `python3 present.py`. Press Enter to advance. The demo creates one temporary task, marks it complete and deletes it. Refresh the dashboard to see changes from the terminal. If needed use the screenshot and logs in evidence/.

**0–1 min · Opening**

Imagine you press Add task and your Wi-Fi drops. The server might already have saved your task. How can the app retry safely? I built TaskFlow to show how an API can handle that failure and how we can prove what happened. The health check on screen reads the database.

**1–2 min · First request**

I’m sending a title and a unique operation key. FastAPI validates the input. SQLite saves the task and the key together. The response says 201 Created. Remember the number in the response. The request ID identifies this particular HTTP call.

**2–3 min · Retry**

Now I send exactly the same request. The response is 200 and the task number stays the same. The request ID changes because this is a separate call. In the concurrency test I sent eight copies at once. Only one created a task. SQLite locks the write transaction before checking the key, so another writer has to wait.

**3–4 min · Conflict**

If I change the title but keep the same key, the API responds with 409 Conflict. Silently returning the old task would hide a client mistake. A fresh operation needs a fresh key.

**4–5 min · Observability**

I’ll mark this task complete and match its request ID to the terminal log. The dashboard separates client errors like the 409 from server failures. It calculates mean latency from elapsed seconds and request count. Polling the metrics endpoint every two seconds would distort both values, so the middleware excludes those reads.

**5–6 min · Security**

Bandit inspected the Python backend and reported no findings. The runtime scan checked nine cases, including extra fields and invalid types. A 422 is a pass when we deliberately send invalid input. These checks do not establish that the service is safe for public access.

**6–7 min · Delivery**

Show the linked issue, PR and your feedback on a classmate’s PR if available. The workflow tests the code, builds the image and checks Compose health. It loads that image into kind, probes the service and saves the evidence. Only successful main runs can publish. Show the actual run and tag when available.

**7–8 min · Kubernetes and conclusion**

The Service routes traffic to one ready pod. A persistent volume keeps the SQLite database across pod replacements. Recreate simplifies storage at the cost of downtime. I’ll delete the demo task now. The main lesson is that the operation key tells us which action the client intended, while the request ID tells us which attempt we observed.

**8–10 min · Q&A**

- **Why one replica?** SQLite serializes writes and the counters live in one process. For multiple replicas I would use PostgreSQL and aggregate metrics across instances.
- **What if the task was deleted?** A replay still returns the original receipt. It cannot recreate the deleted row.
- **What does the trace show?** One HTTP request, its route, status and elapsed time. Distributed tracing would require propagating trace context across services.
- **How would you roll back?** Load the previous tested image by commit tag, change the Deployment image and verify readiness. Check database compatibility before doing so.
- **What would you improve first?** Authenticate users, scope keys by account and expire old receipts to limit retained data.
