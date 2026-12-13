"""
Worker node. Pulls jobs from the coordinator, runs them, pushes results.

For each job:  [normalise (LLM call #1)] -> generate code (LLM call) -> sandbox unit tests -> POST /complete
Failure handling
  * LLM transient errors (429/5xx/timeout)   -> POST /fail retryable  (coordinator applies backoff+jitter)
  * LLM permanent error for this job         -> POST /fail non-retryable (dead-letter)
  * fatal (bad API key)                      -> worker exits
  * coordinator unreachable                  -> exponential backoff, resumes when it is back
  * worker crash (kill -9)                   -> lease expires, coordinator re-queues the job
  * model produced wrong/garbage code        -> NOT a failure: recorded as an outcome
"""
from __future__ import annotations

import argparse
import json
import os
import random
import socket
import sys
import threading
import time
import urllib.error
import urllib.request

from .llm import LLMError, get_backend
from .prompts import clean_normalized, generation_prompt, normalization_prompt
from .sandbox import classify, extract_code, run_tests


class Coordinator:
    def __init__(self, url, token, patience):
        self.url, self.token, self.patience = url.rstrip("/"), token, patience

    def call(self, path, payload):
        """POST with exponential backoff while the coordinator is unreachable."""
        delay, t0 = 0.3, time.time()
        while True:
            try:
                req = urllib.request.Request(self.url + path, data=json.dumps(payload).encode(),
                                             headers={"Content-Type": "application/json", "X-CSB-Token": self.token})
                with urllib.request.urlopen(req, timeout=15) as r:
                    return json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                if e.code == 401:
                    raise SystemExit("coordinator rejected token")
                if e.code < 500:
                    raise
            except (urllib.error.URLError, ConnectionError, socket.timeout, TimeoutError):
                pass
            if time.time() - t0 > self.patience:
                raise SystemExit("coordinator unreachable for too long")
            time.sleep(delay * random.uniform(0.7, 1.3))
            delay = min(delay * 2, 5.0)


class Worker:
    def __init__(self, a):
        self.a = a
        self.id = a.id or f"{socket.gethostname()}-{os.getpid()}"
        self.co = Coordinator(a.coordinator, a.token, a.patience)
        self.models = a.models.split(",") if a.models else None
        self.current = None
        self.stop = threading.Event()
        self.last_call = 0.0

    # ---- heartbeat keeps the lease alive while an LLM call / sandbox run is in progress
    def _heartbeat(self, ttl):
        while not self.stop.wait(ttl / 3):
            jid = self.current
            if jid is not None:
                try:
                    self.co.call("/heartbeat", {"worker_id": self.id, "job_ids": [jid]})
                except SystemExit:
                    return
                except Exception:
                    pass

    def _llm(self, model_spec, prompt):
        if self.a.rps > 0:
            wait = self.last_call + 1.0 / self.a.rps - time.time()
            if wait > 0:
                time.sleep(wait)
            self.last_call = time.time()
        backend, model = get_backend(model_spec)
        return backend.complete(prompt, model=model, max_tokens=self.a.max_tokens, timeout=self.a.llm_timeout)

    def execute(self, job) -> dict:
        t0 = time.time()
        tin = tout = 0
        llm_ms = 0.0
        text, normalized = job["instruction"], None
        if job["norm"]:
            s = time.time()
            raw, u = self._llm(job["model"], normalization_prompt(text, job["variant"]))
            llm_ms += (time.time() - s) * 1000
            tin += u["in"]; tout += u["out"]
            normalized = clean_normalized(raw)
            if not normalized:
                raise LLMError("empty normalisation", retryable=True)
            text = normalized
        prompt = generation_prompt(job["sig"], text)
        s = time.time()
        resp, u = self._llm(job["model"], prompt)
        llm_ms += (time.time() - s) * 1000
        tin += u["in"]; tout += u["out"]
        code = extract_code(resp, job["entry"])
        res = run_tests(code, job["entry"], job["tests"], timeout=self.a.sandbox_timeout,
                        mode=self.a.sandbox) if code else None
        if res is not None and res.get("crashed"):
            raise RuntimeError("sandbox crash: " + str(res.get("error")))   # infra problem -> retry
        c = classify(res)
        c.update(category=job["cat"], response=resp, code=code, normalized=normalized,
                 llm_ms=llm_ms, total_ms=(time.time() - t0) * 1000, tokens_in=tin, tokens_out=tout,
                 detail=[t for t in (res or {}).get("tests", []) if not t["ok"]][:5])
        return c

    def run(self):
        info = self.co.call("/register", {"worker_id": self.id, "host": socket.gethostname(),
                                          "models": self.models or []})
        threading.Thread(target=self._heartbeat, args=(info["lease_ttl"],), daemon=True).start()
        print(f"[{self.id}] registered", flush=True)
        idle = 0.2
        n = 0
        while not self.stop.is_set():
            r = self.co.call("/lease", {"worker_id": self.id, "models": self.models})
            job = r["job"]
            if job is None:
                if r.get("done") and self.a.exit_when_done:
                    break
                time.sleep(idle * random.uniform(0.8, 1.2))
                idle = min(idle * 1.5, 2.0)
                continue
            idle = 0.2
            self.current = job["job_id"]
            try:
                result = self.execute(job)
                self.co.call("/complete", {"worker_id": self.id, "job_id": job["job_id"], "result": result})
                n += 1
            except LLMError as e:
                self.co.call("/fail", {"worker_id": self.id, "job_id": job["job_id"], "error": str(e),
                                       "retryable": e.retryable})
                if e.fatal:
                    print(f"[{self.id}] fatal: {e}", file=sys.stderr, flush=True)
                    break
            except Exception as e:  # noqa  (sandbox/infrastructure problem)
                self.co.call("/fail", {"worker_id": self.id, "job_id": job["job_id"],
                                       "error": f"{type(e).__name__}: {e}", "retryable": True})
            finally:
                self.current = None
        self.stop.set()
        print(f"[{self.id}] exiting after {n} jobs", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--coordinator", default="http://127.0.0.1:8765")
    ap.add_argument("--token", default="dev-token")
    ap.add_argument("--id", default=None)
    ap.add_argument("--models", default="", help="restrict to these models (capability routing)")
    ap.add_argument("--rps", type=float, default=0.0, help="max LLM calls per second for this worker")
    ap.add_argument("--max-tokens", type=int, default=1024)
    ap.add_argument("--llm-timeout", type=float, default=300.0)
    ap.add_argument("--sandbox", choices=["subprocess", "docker"], default="subprocess")
    ap.add_argument("--sandbox-timeout", type=int, default=10)
    ap.add_argument("--patience", type=float, default=120.0, help="seconds to keep retrying an unreachable coordinator")
    ap.add_argument("--exit-when-done", action="store_true")
    Worker(ap.parse_args(argv)).run()


if __name__ == "__main__":
    main()
