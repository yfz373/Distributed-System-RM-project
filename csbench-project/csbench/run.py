"""
Local launcher: one coordinator + N worker processes on this machine.

  python -m csbench.run --models mock:strong,mock:medium,mock:weak --workers 4 --db results/mock.db
  python -m csbench.run --models anthropic:claude-haiku-5-5,ollama:qwen2.5-coder:7b --workers 8

For multi-machine runs start `python -m csbench.coordinator` on one host and
`python -m csbench.worker --coordinator http://HOST:8765` on the others.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time


def spawn(mod, args, env=None, quiet=False):
    kw = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL} if quiet else {}
    return subprocess.Popen([sys.executable, "-m", f"csbench.{mod}", *args], env=env or os.environ.copy(), **kw)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--db", default="results/run.db")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--variants", default="all")
    ap.add_argument("--limit-tasks", type=int, default=0)
    ap.add_argument("--lease-ttl", type=float, default=30.0)
    ap.add_argument("--rps", type=float, default=0.0, help="per-worker LLM calls/second")
    ap.add_argument("--model-concurrency", type=int, default=64)
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--max-tokens", type=int, default=1024)
    ap.add_argument("--max-attempts", type=int, default=4)
    a = ap.parse_args(argv)

    os.makedirs(os.path.dirname(a.db) or ".", exist_ok=True)
    co_args = ["--db", a.db, "--models", a.models, "--port", str(a.port), "--variants", a.variants,
               "--lease-ttl", str(a.lease_ttl), "--model-concurrency", str(a.model_concurrency),
               "--max-attempts", str(a.max_attempts), "--exit-when-done"] + (["--limit-tasks", str(a.limit_tasks)] if a.limit_tasks else []) \
              + (["--quiet"] if a.quiet else [])
    co = spawn("coordinator", co_args)
    time.sleep(0.8)
    ws = [spawn("worker", ["--coordinator", f"http://127.0.0.1:{a.port}", "--id", f"w{i}",
                           "--exit-when-done", "--rps", str(a.rps), "--max-tokens", str(a.max_tokens)], quiet=a.quiet)
          for i in range(a.workers)]
    try:
        co.wait()
        for w in ws:
            try:
                w.wait(timeout=15)
            except subprocess.TimeoutExpired:
                w.kill()
    except KeyboardInterrupt:
        for p in ws + [co]:
            p.terminate()
    return co.returncode


if __name__ == "__main__":
    sys.exit(main())
