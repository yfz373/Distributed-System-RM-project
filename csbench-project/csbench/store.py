"""
Durable coordinator state (SQLite, WAL).

Job state machine:      pending --lease--> leased --complete--> done
                           ^                 |  \\--fail(non-retryable / attempts exhausted)--> dead
                           |                 |
                           +--lease expiry / retryable fail (with backoff)

Guarantees
  * at-least-once execution (a lease that expires is handed to another worker)
  * effectively-once *recording*: the first completion wins, later ones are counted as duplicates
  * late results are accepted: a worker that outlives its lease still delivers useful work
  * all timestamps come from the coordinator's clock -> no clock synchronisation between nodes needed
  * the whole state survives a coordinator crash (checkpoint = the DB itself)
"""
from __future__ import annotations

import json
import random
import sqlite3
import statistics
import threading
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(
  id INTEGER PRIMARY KEY, key TEXT UNIQUE, task_id TEXT, variant TEXT, model TEXT,
  state TEXT DEFAULT 'pending', attempts INTEGER DEFAULT 0, not_before REAL DEFAULT 0,
  first_leased REAL, last_error TEXT, created REAL, updated REAL);
CREATE INDEX IF NOT EXISTS jobs_state ON jobs(state, not_before);
CREATE TABLE IF NOT EXISTS leases(
  job_id INTEGER, worker_id TEXT, leased_at REAL, expires_at REAL, speculative INTEGER DEFAULT 0,
  PRIMARY KEY(job_id, worker_id));
CREATE TABLE IF NOT EXISTS results(
  job_id INTEGER PRIMARY KEY, task_id TEXT, variant TEXT, model TEXT, category TEXT,
  outcome TEXT, passed INTEGER, n_tests INTEGER, n_passed INTEGER, n_critical_failed INTEGER,
  response TEXT, code TEXT, normalized TEXT, llm_ms REAL, total_ms REAL,
  tokens_in INTEGER, tokens_out INTEGER, worker_id TEXT, attempts INTEGER, finished_at REAL, detail TEXT);
CREATE TABLE IF NOT EXISTS workers(id TEXT PRIMARY KEY, host TEXT, models TEXT, registered REAL, last_seen REAL, jobs_done INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS counters(name TEXT PRIMARY KEY, value INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS events(ts REAL, kind TEXT, job_id INTEGER, worker_id TEXT, info TEXT);
"""


class Store:
    def __init__(self, path: str, lease_ttl=30.0, max_attempts=4, backoff_base=1.0, backoff_cap=30.0,
                 model_concurrency=64, speculative=True, spec_min_age=5.0, spec_factor=3.0):
        self.path = path
        self.lease_ttl, self.max_attempts = lease_ttl, max_attempts
        self.backoff_base, self.backoff_cap = backoff_base, backoff_cap
        self.model_concurrency = model_concurrency
        self.speculative, self.spec_min_age, self.spec_factor = speculative, spec_min_age, spec_factor
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=NORMAL")
        self.db.executescript(SCHEMA)

    # -------------------------------------------------------------- helpers
    def _ev(self, kind, job_id=None, worker=None, info=None):
        self.db.execute("INSERT INTO events VALUES(?,?,?,?,?)", (time.time(), kind, job_id, worker, info))

    def _count(self, name, n=1):
        self.db.execute("INSERT INTO counters(name,value) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET value=value+?",
                        (name, n, n))

    def _tx(self):
        return _Tx(self)

    # -------------------------------------------------------------- seeding (idempotent => resume)
    def seed(self, jobs: list[tuple[str, str, str]]) -> int:
        """jobs = [(task_id, variant, model)] in the desired scheduling order."""
        now, added = time.time(), 0
        with self.lock, self._tx():
            for task_id, variant, model in jobs:
                cur = self.db.execute(
                    "INSERT OR IGNORE INTO jobs(key,task_id,variant,model,created,updated) VALUES(?,?,?,?,?,?)",
                    (f"{model}|{variant}|{task_id}", task_id, variant, model, now, now))
                added += cur.rowcount
        return added

    # -------------------------------------------------------------- worker registry
    def register(self, worker_id, host, models):
        now = time.time()
        with self.lock:
            self.db.execute("INSERT INTO workers(id,host,models,registered,last_seen) VALUES(?,?,?,?,?) "
                            "ON CONFLICT(id) DO UPDATE SET last_seen=?, host=?, models=?",
                            (worker_id, host, json.dumps(models), now, now, now, host, json.dumps(models)))

    def touch(self, worker_id):
        self.db.execute("UPDATE workers SET last_seen=? WHERE id=?", (time.time(), worker_id))

    # -------------------------------------------------------------- scheduling
    def lease(self, worker_id, models=None):
        """Return a job row (dict) or None. Prefers fresh work; else tries a speculative duplicate."""
        now = time.time()
        with self.lock:
            self.touch(worker_id)
            inflight = {r["model"]: r["n"] for r in self.db.execute(
                "SELECT model, COUNT(*) n FROM jobs WHERE state='leased' GROUP BY model")}
            q = "SELECT * FROM jobs WHERE state='pending' AND not_before<=?"
            args = [now]
            if models:
                q += f" AND model IN ({','.join('?' * len(models))})"
                args += list(models)
            q += " ORDER BY id LIMIT 200"
            row = None
            for cand in self.db.execute(q, args):
                if inflight.get(cand["model"], 0) < self.model_concurrency:
                    row = cand
                    break
            if row is not None:
                with self._tx():
                    self.db.execute("UPDATE jobs SET state='leased', attempts=attempts+1, updated=?, "
                                    "first_leased=COALESCE(first_leased,?) WHERE id=?", (now, now, row["id"]))
                    self.db.execute("INSERT OR REPLACE INTO leases VALUES(?,?,?,?,0)",
                                    (row["id"], worker_id, now, now + self.lease_ttl))
                    self._ev("lease", row["id"], worker_id, f"attempt={row['attempts'] + 1}")
                return dict(self.db.execute("SELECT * FROM jobs WHERE id=?", (row["id"],)).fetchone())
            return self._speculative(worker_id, models, now)

    def _speculative(self, worker_id, models, now):
        """Straggler mitigation (MapReduce 'backup tasks'): when nothing is pending, re-issue a job whose
        single lease has been running much longer than the typical job. First completion wins."""
        if not self.speculative:
            return None
        durs = [r[0] for r in self.db.execute("SELECT total_ms FROM results ORDER BY finished_at DESC LIMIT 100")]
        med = statistics.median(durs) / 1000.0 if len(durs) >= 5 else None
        thr = max(self.spec_min_age, self.spec_factor * med) if med else self.spec_min_age * 2
        q = ("SELECT j.*, MIN(l.leased_at) leased_at, COUNT(l.worker_id) nl, "
             "SUM(CASE WHEN l.worker_id=? THEN 1 ELSE 0 END) mine "
             "FROM jobs j JOIN leases l ON l.job_id=j.id WHERE j.state='leased' GROUP BY j.id "
             "HAVING nl=1 AND mine=0 AND ?-leased_at>? ORDER BY leased_at LIMIT 1")
        row = self.db.execute(q, (worker_id, now, thr)).fetchone()
        if row is None or (models and row["model"] not in models):
            return None
        with self._tx():
            self.db.execute("INSERT OR REPLACE INTO leases VALUES(?,?,?,?,1)",
                            (row["id"], worker_id, now, now + self.lease_ttl))
            self._count("speculative_leases")
            self._ev("speculative", row["id"], worker_id, f"age={now - row['leased_at']:.1f}s thr={thr:.1f}s")
        return dict(self.db.execute("SELECT * FROM jobs WHERE id=?", (row["id"],)).fetchone())

    def heartbeat(self, worker_id, job_ids):
        now = time.time()
        with self.lock:
            self.touch(worker_id)
            alive = []
            for jid in job_ids:
                cur = self.db.execute("UPDATE leases SET expires_at=? WHERE job_id=? AND worker_id=?",
                                      (now + self.lease_ttl, jid, worker_id))
                st = self.db.execute("SELECT state FROM jobs WHERE id=?", (jid,)).fetchone()
                if cur.rowcount and st and st["state"] == "leased":
                    alive.append(jid)
            return alive

    # -------------------------------------------------------------- completion / failure
    def complete(self, worker_id, job_id, r: dict) -> str:
        now = time.time()
        with self.lock:
            job = self.db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            if job is None:
                return "unknown"
            if job["state"] == "done":
                self._count("duplicate_completions")
                self._ev("duplicate", job_id, worker_id)
                return "duplicate"
            late = job["state"] != "leased"
            with self._tx():
                self.db.execute(
                    "INSERT OR IGNORE INTO results VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (job_id, job["task_id"], job["variant"], job["model"], r.get("category"),
                     r["outcome"], int(r["outcome"] == "pass"), r.get("n_tests"), r.get("n_passed"),
                     r.get("n_critical_failed"), r.get("response"), r.get("code"), r.get("normalized"),
                     r.get("llm_ms"), r.get("total_ms"), r.get("tokens_in"), r.get("tokens_out"),
                     worker_id, job["attempts"], now, json.dumps(r.get("detail"))))
                self.db.execute("UPDATE jobs SET state='done', updated=? WHERE id=?", (now, job_id))
                self.db.execute("DELETE FROM leases WHERE job_id=?", (job_id,))
                self.db.execute("UPDATE workers SET jobs_done=jobs_done+1 WHERE id=?", (worker_id,))
                if late:
                    self._count("late_completions")
                self._ev("complete", job_id, worker_id, "late" if late else "")
            return "late" if late else "ok"

    def fail(self, worker_id, job_id, error: str, retryable: bool) -> str:
        now = time.time()
        with self.lock, self._tx():
            job = self.db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            if job is None or job["state"] == "done":
                return "ignored"
            self.db.execute("DELETE FROM leases WHERE job_id=? AND worker_id=?", (job_id, worker_id))
            left = self.db.execute("SELECT COUNT(*) FROM leases WHERE job_id=?", (job_id,)).fetchone()[0]
            if left:                      # another (speculative) copy is still running
                return "other_lease_active"
            return self._requeue_or_kill(job, error, retryable, now)

    def _requeue_or_kill(self, job, error, retryable, now):
        if retryable and job["attempts"] < self.max_attempts:
            delay = min(self.backoff_cap, self.backoff_base * 2 ** (job["attempts"] - 1))
            delay *= random.uniform(0.5, 1.5)          # jitter: avoids synchronized retry storms
            self.db.execute("UPDATE jobs SET state='pending', not_before=?, last_error=?, updated=? WHERE id=?",
                            (now + delay, error[:300], now, job["id"]))
            self._count("retries")
            self._ev("retry", job["id"], None, f"in {delay:.1f}s: {error[:120]}")
            return "retry"
        self.db.execute("UPDATE jobs SET state='dead', last_error=?, updated=? WHERE id=?",
                        (error[:300], now, job["id"]))
        self._count("dead_letters")
        self._ev("dead", job["id"], None, error[:120])
        return "dead"

    def reap(self) -> int:
        """Failure detector: leases whose TTL elapsed (worker crashed / partitioned) are removed."""
        now = time.time()
        n = 0
        with self.lock, self._tx():
            self.db.execute("DELETE FROM leases WHERE expires_at<? AND job_id IN (SELECT id FROM jobs WHERE state='done')", (now,))
            expired = self.db.execute("SELECT DISTINCT job_id FROM leases WHERE expires_at<?", (now,)).fetchall()
            for (jid,) in [tuple(r) for r in expired]:
                self.db.execute("DELETE FROM leases WHERE job_id=? AND expires_at<?", (jid, now))
                left = self.db.execute("SELECT COUNT(*) FROM leases WHERE job_id=?", (jid,)).fetchone()[0]
                job = self.db.execute("SELECT * FROM jobs WHERE id=?", (jid,)).fetchone()
                if left == 0 and job["state"] == "leased":
                    self._count("lease_expirations")
                    self._ev("lease_expired", jid, None)
                    self._requeue_or_kill(job, "lease expired (worker lost)", True, now)
                    n += 1
        return n

    # -------------------------------------------------------------- introspection
    def status(self) -> dict:
        now = time.time()
        with self.lock:
            st = {r["state"]: r["n"] for r in self.db.execute("SELECT state, COUNT(*) n FROM jobs GROUP BY state")}
            ctr = {r["name"]: r["value"] for r in self.db.execute("SELECT * FROM counters")}
            workers = [dict(r) for r in self.db.execute(
                "SELECT id, host, jobs_done, ?-last_seen AS idle_s FROM workers ORDER BY id", (now,))]
            span = self.db.execute("SELECT MIN(first_leased), MAX(finished_at), COUNT(*) FROM jobs j JOIN results r ON r.job_id=j.id").fetchone()
        total = sum(st.values())
        return {"total": total, "pending": st.get("pending", 0), "leased": st.get("leased", 0),
                "done": st.get("done", 0), "dead": st.get("dead", 0), "counters": ctr,
                "workers": workers, "finished": total > 0 and st.get("pending", 0) + st.get("leased", 0) == 0,
                "first_lease": span[0], "last_finish": span[1]}


class _Tx:
    """BEGIN IMMEDIATE ... COMMIT/ROLLBACK (not re-entrant; callers hold store.lock)."""
    def __init__(self, s):
        self.s = s

    def __enter__(self):
        self.s.db.execute("BEGIN IMMEDIATE")
        return self

    def __exit__(self, et, ev, tb):
        self.s.db.execute("ROLLBACK" if et is not None else "COMMIT")
        return False
