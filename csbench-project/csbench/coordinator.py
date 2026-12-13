"""
Coordinator. Pull-based work distribution over HTTP/JSON.

  POST /register   {worker_id, host, models}
  POST /lease      {worker_id, models?}            -> {job|null, done}
  POST /heartbeat  {worker_id, job_ids}            -> {alive:[...]}
  POST /complete   {worker_id, job_id, result}     -> {status: ok|late|duplicate}
  POST /fail       {worker_id, job_id, error, retryable}
  GET  /status                                      -> counts, counters, workers

All requests carry the shared secret in header X-CSB-Token.
Run:  python -m csbench.coordinator --db results/run.db --models mock:medium --port 8765 --exit-when-done
Restarting with the same --db resumes the run (seeding is idempotent, leases are persisted).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .prompts import VARIANTS, job_payload
from .store import Store
from .tasks_data import TASKS

TASK_BY_ID = {t.id: t for t in TASKS}


def make_handler(store: Store, token: str, state: dict):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):  # quiet
            pass

        def _send(self, code, obj):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _auth(self):
            if self.headers.get("X-CSB-Token") != token:
                self._send(401, {"error": "bad token"})
                return False
            return True

        def do_GET(self):
            if not self._auth():
                return
            if self.path == "/status":
                self._send(200, store.status())
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            if not self._auth():
                return
            try:
                n = int(self.headers.get("Content-Length", 0))
                req = json.loads(self.rfile.read(n) or b"{}")
                self._send(200, self.route(req))
            except Exception as e:  # noqa
                self._send(500, {"error": f"{type(e).__name__}: {e}"})

        def route(self, req):
            p = self.path
            if p == "/register":
                store.register(req["worker_id"], req.get("host", ""), req.get("models", []))
                return {"ok": True, "lease_ttl": store.lease_ttl}
            if p == "/lease":
                row = store.lease(req["worker_id"], req.get("models"))
                if row is None:
                    return {"job": None, "done": store.status()["finished"]}
                payload = job_payload(TASK_BY_ID[row["task_id"]], row["variant"])
                payload.update(job_id=row["id"], model=row["model"], attempt=row["attempts"],
                               lease_ttl=store.lease_ttl)
                return {"job": payload, "done": False}
            if p == "/heartbeat":
                return {"alive": store.heartbeat(req["worker_id"], req["job_ids"])}
            if p == "/complete":
                return {"status": store.complete(req["worker_id"], req["job_id"], req["result"])}
            if p == "/fail":
                return {"status": store.fail(req["worker_id"], req["job_id"], req.get("error", ""),
                                             bool(req.get("retryable", True)))}
            return {"error": "unknown route"}

    return H


def seed_jobs(store: Store, models, variants, seed=0, shuffle=False):
    jobs = [(t.id, v, m) for t in TASKS for v in variants for m in models]
    if shuffle:
        random.Random(seed).shuffle(jobs)
    return store.seed(jobs)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="results/run.db")
    ap.add_argument("--models", required=True, help="comma separated provider:model list")
    ap.add_argument("--variants", default="all", help="'all' or comma separated subset")
    ap.add_argument("--limit-tasks", type=int, default=0, help="use only the first N tasks (debug)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--token", default="dev-token")
    ap.add_argument("--lease-ttl", type=float, default=30.0)
    ap.add_argument("--max-attempts", type=int, default=4)
    ap.add_argument("--backoff-base", type=float, default=1.0)
    ap.add_argument("--model-concurrency", type=int, default=64,
                    help="max in-flight jobs per model (back-pressure towards provider rate limits)")
    ap.add_argument("--no-speculative", action="store_true")
    ap.add_argument("--exit-when-done", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)

    store = Store(a.db, lease_ttl=a.lease_ttl, max_attempts=a.max_attempts, backoff_base=a.backoff_base,
                  model_concurrency=a.model_concurrency, speculative=not a.no_speculative)
    variants = VARIANTS if a.variants == "all" else a.variants.split(",")
    if a.limit_tasks:
        del TASKS[a.limit_tasks:]
    models = a.models.split(",")
    added = seed_jobs(store, models, variants)
    st = store.status()
    print(f"[coordinator] db={a.db} seeded +{added} jobs; total={st['total']} done={st['done']} "
          f"pending={st['pending']} listening on {a.host}:{a.port}", flush=True)

    stop = threading.Event()

    def reaper():
        while not stop.is_set():
            try:
                n = store.reap()
                if n and not a.quiet:
                    print(f"[coordinator] reaped {n} expired lease(s)", flush=True)
            except Exception as e:  # noqa
                print("[coordinator] reaper error", e, file=sys.stderr)
            stop.wait(min(1.0, a.lease_ttl / 4))

    threading.Thread(target=reaper, daemon=True).start()
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(store, a.token, {}))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    try:
        while True:
            time.sleep(0.5)
            s = store.status()
            if a.exit_when_done and s["finished"]:
                time.sleep(1.5)    # let workers observe done=True
                break
            if not a.quiet and int(time.time()) % 10 == 0:
                print(f"[coordinator] done={s['done']}/{s['total']} leased={s['leased']} "
                      f"pending={s['pending']} dead={s['dead']} workers={len(s['workers'])}", flush=True)
                time.sleep(1)
    except KeyboardInterrupt:
        pass
    stop.set()
    srv.shutdown()
    s = store.status()
    print(f"[coordinator] finished: done={s['done']} dead={s['dead']} counters={s['counters']}", flush=True)


if __name__ == "__main__":
    main()
