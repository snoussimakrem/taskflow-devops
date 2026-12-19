import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient

tmp = tempfile.TemporaryDirectory()
os.environ["TASK_DB"] = tmp.name + "/test.db"
from app import app

class Tests(unittest.TestCase):
    def setUp(self):
        self.c = TestClient(app)

    def test_crud(self):
        r = self.c.post("/tasks", json={"title":"demo"})
        self.assertEqual(r.status_code,201)
        url = "/tasks/"+str(r.json()["id"])
        self.assertEqual(self.c.patch(url,json={"done":True}).status_code,200)
        self.assertEqual(self.c.get("/tasks").json()[0]["done"],1)
        self.assertEqual(self.c.delete(url).status_code,204)
        self.assertEqual(self.c.delete(url).status_code,404)

    def test_validation(self):
        for title in ("  ","x"*121,None):
            self.assertEqual(self.c.post("/tasks",json={"title":title}).status_code,422)

    def test_parallel_replay(self):
        def post(title):
            return self.c.post("/tasks",headers={"Idempotency-Key":"abc"},json={"title":title})
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(post,["demo"]*8))
        self.assertEqual(sorted(r.status_code for r in results),[200]*7+[201])
        self.assertEqual(len({r.json()["id"] for r in results}),1)
        self.assertEqual(post("different").status_code,409)
        url = "/tasks/"+str(results[0].json()["id"])
        self.c.delete(url)
        self.assertEqual(post("demo").status_code,200)
        self.assertEqual(self.c.delete(url).status_code,404)

    def test_observe(self):
        self.assertEqual(self.c.get("/health").json(),{"status":"ok"})
        r=self.c.get("/metrics")
        self.assertIn("taskflow_seconds_total",r.text)
        self.assertEqual(len(r.headers["X-Request-ID"]),32)
        self.assertEqual(self.c.get("/").status_code,200)
