import os
import sqlite3
import subprocess
import sys
import time

import pytest

from csbench import prompts
from csbench.analyze import holm, mcnemar_exact, wilson
from csbench.sandbox import classify, extract_code, run_tests
from csbench.store import Store
from csbench.tasks_data import TASKS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ------------------------------------------------------------------ dataset
def test_dataset_shape():
    assert len(TASKS) == 100
    assert len({t.id for t in TASKS}) == 100
    assert len({t.entry for t in TASKS}) == 100          # entry names must be unique (mock + analysis rely on it)
    for cat in ("NEG", "COND", "NUM", "PLAIN"):
        assert sum(t.cat == cat for t in TASKS) == 25
    for t in TASKS:
        assert t.en != t.idn != t.so
        if t.cat != "PLAIN":
            assert any(x["critical"] for x in t.tests), t.id   # every constrained task has a requirement-critical test


@pytest.mark.parametrize("t", TASKS, ids=lambda t: t.id)
def test_reference_solution_passes(t):
    res = run_tests(t.solution, t.entry, t.tests)
    assert classify(res)["outcome"] == "pass", res


def test_prompts_identical_scaffold():
    t = TASKS[0]
    a = prompts.generation_prompt(t, prompts.instruction(t, "en"))
    b = prompts.generation_prompt(t, prompts.instruction(t, "cs_so"))
    assert a.split("\n\n", 1)[1] == b.split("\n\n", 1)[1]


# ------------------------------------------------------------------ sandbox
SPEC = [{"args": "1, 2", "expected": "3", "critical": False, "nomutate": False}]


def outcome(code):
    return classify(run_tests(code, "f", SPEC, timeout=5))["outcome"]


def test_sandbox_outcomes():
    assert outcome("def f(a, b): return a + b") == "pass"
    assert outcome("def f(a, b): return a - b") == "logic_error"
    assert outcome("def f(a, b): return a +") == "syntax_error"
    assert outcome("def g(a, b): return 3") == "missing_function"
    assert outcome("def f(a, b): raise KeyError()") == "runtime_error"
    assert outcome("def f(a, b):\n    while True: pass") == "timeout"
    assert outcome("while True: pass\ndef f(a,b): return 3") == "timeout"


def test_sandbox_blocks_dangerous_calls(tmp_path):
    marker = tmp_path / "pwned"
    for body in (f"import os; os.system('touch {marker}')",
                 f"import subprocess; subprocess.run(['touch', '{marker}'])",
                 f"open('{marker}', 'w').write('x')",
                 "import socket; socket.create_connection(('example.com', 80), 1)"):
        code = f"def f(a, b):\n    {body}\n    return 3"
        assert outcome(code) != "pass"
    assert not marker.exists()


def test_sandbox_memory_bomb():
    assert outcome("def f(a, b):\n    x = bytearray(4 * 1024**3)\n    return 3") != "pass"


def test_extract_code():
    assert extract_code("hi\n```python\ndef f(): pass\n```\nbye", "f").strip() == "def f(): pass"
    assert extract_code("no code here", "f") is None
    assert "def f" in extract_code("def f(): pass", "f")


def test_requirement_violation_taxonomy():
    spec = [{"args": "[3,1]", "expected": "[1,3]", "critical": False, "nomutate": False},
            {"args": "[2,2]", "expected": "[2,2]", "critical": True, "nomutate": False}]
    r = run_tests("def f(x): return sorted(set(x))", "f", spec)
    assert classify(r)["outcome"] == "requirement_violation"


# ------------------------------------------------------------------ store semantics
@pytest.fixture
def store(tmp_path):
    return Store(str(tmp_path / "s.db"), lease_ttl=0.3, max_attempts=3, backoff_base=0.01, speculative=False)


def ok_result(outcome="pass"):
    return {"outcome": outcome, "n_tests": 1, "n_passed": 1, "n_critical_failed": 0, "category": "NEG"}


def test_seed_idempotent(store):
    jobs = [("T001", "en", "m"), ("T002", "en", "m")]
    assert store.seed(jobs) == 2
    assert store.seed(jobs) == 0


def test_lease_expiry_requeues_and_late_result_accepted(store):
    store.seed([("T001", "en", "m")])
    j = store.lease("w1")
    assert store.lease("w2") is None            # nothing else pending
    time.sleep(0.4)
    assert store.reap() == 1                    # w1 presumed dead
    time.sleep(0.05)
    j2 = store.lease("w2")
    assert j2["id"] == j["id"] and j2["attempts"] == 2
    assert store.complete("w2", j["id"], ok_result()) == "ok"
    assert store.complete("w1", j["id"], ok_result()) == "duplicate"      # w1 wakes up later
    assert store.status()["counters"]["duplicate_completions"] == 1
    n = store.db.execute("SELECT COUNT(*) FROM results").fetchone()[0]
    assert n == 1


def test_late_completion_accepted_when_requeued(store):
    store.seed([("T001", "en", "m")])
    j = store.lease("w1")
    time.sleep(0.4); store.reap()
    assert store.complete("w1", j["id"], ok_result()) == "late"           # useful work is not thrown away
    assert store.status()["done"] == 1


def test_retry_then_dead_letter(store):
    store.seed([("T001", "en", "m")])
    for i in range(3):
        time.sleep(0.05 * 2 ** i)
        j = None
        for _ in range(50):
            j = store.lease("w")
            if j: break
            time.sleep(0.05)
        assert j is not None
        r = store.fail("w", j["id"], "boom", True)
    assert r == "dead"
    assert store.status()["dead"] == 1


def test_nonretryable_goes_dead(store):
    store.seed([("T001", "en", "m")])
    j = store.lease("w")
    assert store.fail("w", j["id"], "bad request", False) == "dead"


def test_heartbeat_extends_lease(store):
    store.seed([("T001", "en", "m")])
    j = store.lease("w")
    for _ in range(4):
        time.sleep(0.15)
        assert store.heartbeat("w", [j["id"]]) == [j["id"]]
        assert store.reap() == 0


def test_model_routing_and_backpressure(tmp_path):
    s = Store(str(tmp_path / "b.db"), model_concurrency=1, speculative=False)
    s.seed([("T001", "en", "A"), ("T002", "en", "A"), ("T001", "en", "B")])
    assert s.lease("w1", ["B"])["model"] == "B"          # capability routing
    assert s.lease("w2", ["A"])["model"] == "A"
    assert s.lease("w3", ["A"]) is None                  # per-model cap = 1 in flight


def test_speculative_execution(tmp_path):
    s = Store(str(tmp_path / "x.db"), lease_ttl=60, speculative=True, spec_min_age=0.1)
    s.seed([("T001", "en", "m")])
    j = s.lease("slow")
    assert s.lease("fast") is None                       # too young
    time.sleep(0.5)
    j2 = s.lease("fast")                                 # straggler -> backup copy
    assert j2 and j2["id"] == j["id"]
    assert s.complete("fast", j["id"], ok_result()) == "ok"
    assert s.complete("slow", j["id"], ok_result()) == "duplicate"


# ------------------------------------------------------------------ statistics
def test_stats_helpers():
    lo, hi = wilson(50, 100)
    assert 0.40 < lo < 0.41 and 0.59 < hi < 0.60
    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(10, 0) < 0.01
    assert abs(mcnemar_exact(5, 5) - 1.0) < 1e-9
    adj = holm([0.01, 0.04, 0.03])
    assert list(adj) == pytest.approx([0.03, 0.06, 0.06])


# ------------------------------------------------------------------ end to end
def test_end_to_end_small(tmp_path):
    db = str(tmp_path / "e2e.db")
    r = subprocess.run([sys.executable, "-m", "csbench.run", "--models", "mock:strong", "--workers", "2",
                        "--db", db, "--port", "8890", "--limit-tasks", "4", "--quiet"],
                       cwd=ROOT, timeout=120, env={**os.environ, "CSB_MOCK_LATENCY": "0.01"})
    assert r.returncode == 0
    con = sqlite3.connect(db)
    assert con.execute("SELECT COUNT(*) FROM results").fetchone()[0] == 4 * len(prompts.VARIANTS)
    assert con.execute("SELECT COUNT(*) FROM jobs WHERE state!='done'").fetchone()[0] == 0
