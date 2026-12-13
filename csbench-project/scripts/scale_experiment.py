"""
Scalability experiment: how does makespan shrink as workers are added?

Uses the simulated LLM with a fixed mean latency (the LLM call is I/O wait, like a real API call)
so the experiment isolates the *distribution layer* (coordinator, leasing, sandbox).

  python scripts/scale_experiment.py --workers 1,2,4,8,16 --jobs 200 --latency 0.4

Outputs results/scaling.csv, results/scaling.json and results/fig_scaling.png.
Fits  Amdahl: S(N)=1/((1-p)+p/N)   and the Universal Scalability Law X(N)=l*N/(1+s(N-1)+k*N(N-1)).
NOTE: measured on whatever machine runs it; with few CPU cores the CPU-bound sandbox step limits speedup.
"""
import argparse
import json
import os
import sqlite3
import subprocess
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def one_run(n_workers, jobs, latency, port, tag):
    db = f"/tmp/scale_{tag}.db"
    for ext in ("", "-wal", "-shm"):
        if os.path.exists(db + ext):
            os.remove(db + ext)
    env = {**os.environ, "CSB_MOCK_LATENCY": str(latency)}
    n_tasks = max(1, jobs // 5)
    t0 = time.time()
    subprocess.run([sys.executable, "-m", "csbench.run", "--models", "mock:medium", "--workers", str(n_workers),
                    "--db", db, "--port", str(port), "--limit-tasks", str(n_tasks), "--quiet"],
                   cwd=ROOT, env=env, check=True)
    wall = time.time() - t0
    con = sqlite3.connect(db)
    first, last, n = con.execute("SELECT MIN(j.first_leased), MAX(r.finished_at), COUNT(*) "
                                 "FROM jobs j JOIN results r ON r.job_id=j.id").fetchone()
    return {"workers": n_workers, "jobs": n, "makespan_s": last - first, "wall_s": wall}


def fit(rows):
    N = np.array([r["workers"] for r in rows], float)
    X = np.array([r["throughput"] for r in rows])
    best = None
    for s in np.linspace(0, 0.5, 201):
        for k in np.linspace(0, 0.05, 201):
            lam = X[0]
            pred = lam * N / (1 + s * (N - 1) + k * N * (N - 1))
            err = ((pred - X) ** 2).sum()
            if best is None or err < best[0]:
                best = (err, s, k)
    _, s, k = best
    ss = 1 - ((X - (X[0] * N / (1 + s * (N - 1) + k * N * (N - 1)))) ** 2).sum() / ((X - X.mean()) ** 2).sum()
    return {"sigma": s, "kappa": k, "r2": ss}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", default="1,2,4,8,16")
    ap.add_argument("--jobs", type=int, default=200)
    ap.add_argument("--latency", type=float, default=0.4)
    ap.add_argument("--port", type=int, default=8830)
    a = ap.parse_args()
    rows = []
    for i, w in enumerate(int(x) for x in a.workers.split(",")):
        r = one_run(w, a.jobs, a.latency, a.port + i, f"w{w}")
        r["throughput"] = r["jobs"] / r["makespan_s"]
        rows.append(r)
        print(r, flush=True)
    base = rows[0]
    for r in rows:
        r["speedup"] = base["makespan_s"] / r["makespan_s"]
        r["efficiency"] = r["speedup"] / (r["workers"] / base["workers"])
    f = fit(rows)
    out = {"latency_s": a.latency, "cpu_count": os.cpu_count(), "rows": rows, "usl_fit": f}
    json.dump(out, open(f"{ROOT}/results/scaling.json", "w"), indent=1)
    import pandas as pd
    pd.DataFrame(rows).to_csv(f"{ROOT}/results/scaling.csv", index=False)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    N = np.array([r["workers"] for r in rows])
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    ax[0].plot(N, [r["speedup"] for r in rows], "o-", label="measured")
    ax[0].plot(N, N, "k--", lw=0.8, label="ideal")
    ax[0].set_xlabel("workers"); ax[0].set_ylabel("speedup"); ax[0].legend(); ax[0].set_title("Speedup")
    ax[1].plot(N, [r["efficiency"] for r in rows], "o-")
    ax[1].set_ylim(0, 1.1); ax[1].set_xlabel("workers"); ax[1].set_ylabel("efficiency"); ax[1].set_title("Parallel efficiency")
    fig.suptitle(f"{rows[0]['jobs']} jobs, mean LLM latency {a.latency}s, {os.cpu_count()} CPU core(s)", fontsize=9)
    fig.tight_layout(); fig.savefig(f"{ROOT}/results/fig_scaling.png", dpi=150)
    print(json.dumps(out["usl_fit"]))


if __name__ == "__main__":
    main()
