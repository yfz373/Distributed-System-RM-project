"""
Fault-injection ("chaos") experiment.

Run A (baseline): clean run.
Run B (chaos)   : same jobs, while we
                    * SIGKILL a random worker every ~1.5 s and start a replacement,
                    * SIGKILL the coordinator once, leave it down for a few seconds, restart it on the DB,
                    * make 15% of simulated LLM calls fail with HTTP 503.
Pass criteria: every job finishes exactly once (no loss, no double-recording) and the recorded
outcome of every job equals the baseline outcome (the simulator is deterministic per job).

  python scripts/chaos_test.py --tasks 40
"""
import argparse
import json
import os
import random
import signal
import sqlite3
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable


def rm(db):
    for e in ("", "-wal", "-shm"):
        if os.path.exists(db + e):
            os.remove(db + e)


def co_cmd(db, port, tasks, ttl):
    return [PY, "-m", "csbench.coordinator", "--db", db, "--models", "mock:medium", "--port", str(port),
            "--limit-tasks", str(tasks), "--lease-ttl", str(ttl), "--backoff-base", "0.3",
            "--max-attempts", "10", "--exit-when-done", "--quiet"]


def worker(i, port, env):
    return subprocess.Popen([PY, "-m", "csbench.worker", "--coordinator", f"http://127.0.0.1:{port}",
                             "--id", i, "--exit-when-done", "--patience", "60"], cwd=ROOT, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def outcomes(db):
    con = sqlite3.connect(db)
    return {k: o for k, o in con.execute("SELECT j.key, r.outcome FROM jobs j JOIN results r ON r.job_id=j.id")}, \
        dict(con.execute("SELECT name, value FROM counters").fetchall()), \
        con.execute("SELECT COUNT(*), COUNT(DISTINCT job_id) FROM results").fetchone(), \
        con.execute("SELECT state, COUNT(*) FROM jobs GROUP BY 1").fetchall()


def run(db, port, tasks, workers, chaos, ttl):
    rm(db)
    env = {**os.environ, "CSB_MOCK_LATENCY": "0.1", "CSB_MOCK_FAIL_RATE": "0.15" if chaos else "0"}
    t0 = time.time()
    co = subprocess.Popen(co_cmd(db, port, tasks, ttl), cwd=ROOT, env=env)
    time.sleep(1.0)
    ws = {f"w{i}": worker(f"w{i}", port, env) for i in range(workers)}
    kills = {"worker": 0, "coordinator": 0}
    nxt, serial, co_killed = time.time() + 1.5, workers, False
    while co.poll() is None:
        time.sleep(0.2)
        if chaos:
            if time.time() > nxt:
                victim = random.choice(list(ws))
                if ws[victim].poll() is None:
                    ws[victim].send_signal(signal.SIGKILL)
                    kills["worker"] += 1
                del ws[victim]
                ws[f"w{serial}"] = worker(f"w{serial}", port, env)
                serial += 1
                nxt = time.time() + random.uniform(1.0, 2.0)
            if not co_killed and time.time() - t0 > 5.0:
                co.send_signal(signal.SIGKILL)
                co.wait()
                kills["coordinator"] += 1
                co_killed = True
                time.sleep(3.0)                         # outage
                co = subprocess.Popen(co_cmd(db, port, tasks, ttl), cwd=ROOT, env=env)
        # keep the worker pool alive: replace workers that exited early (not done yet)
    for w in ws.values():
        try:
            w.wait(timeout=10)
        except subprocess.TimeoutExpired:
            w.kill()
    return time.time() - t0, kills


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", type=int, default=40)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--ttl", type=float, default=3.0)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    random.seed(a.seed)
    dbA, dbB = f"/tmp/chaos_clean.db", f"/tmp/chaos_faulty.db"
    tA, _ = run(dbA, 8840, a.tasks, a.workers, False, a.ttl)
    oA, cA, (nA, dA), sA = outcomes(dbA)
    print(f"baseline: {nA} results in {tA:.1f}s", flush=True)
    tB, kills = run(dbB, 8841, a.tasks, a.workers, True, a.ttl)
    oB, cB, (nB, dB), sB = outcomes(dbB)
    mismatch = [k for k in oA if oB.get(k) != oA[k]]
    report = {
        "jobs": len(oA), "baseline_seconds": round(tA, 1), "chaos_seconds": round(tB, 1),
        "slowdown": round(tB / tA, 2), "kills": kills, "baseline_counters": cA, "chaos_counters": cB,
        "result_rows_chaos": nB, "distinct_jobs_with_result": dB, "job_states_chaos": dict(sB),
        "lost_jobs": len(oA) - len(oB), "outcome_mismatches_vs_baseline": len(mismatch),
        "PASS": (nB == dB == len(oA)) and not mismatch and dict(sB).get("done") == len(oA),
    }
    json.dump(report, open(f"{ROOT}/results/chaos_report.json", "w"), indent=1)
    print(json.dumps(report, indent=1))
    sys.exit(0 if report["PASS"] else 1)


if __name__ == "__main__":
    main()
