"""
Sandboxed execution of model-generated code + outcome classification.

Isolation layers (subprocess mode, the default):
  1. separate process in its own session/process group (killed as a whole on timeout)
  2. POSIX rlimits: address space, CPU seconds, file size, number of processes
  3. python -I (isolated mode), scrubbed environment, throw-away working directory
  4. audit hook inside the harness blocks subprocess / exec / sockets / writes outside the workdir
  5. (optional, if permitted by the kernel) `unshare -n` -> no network namespace
Docker mode (`mode="docker"`) adds a container boundary (--network none, memory/pids limits).
NOTE: subprocess mode is *defence in depth for benchmark code*, not a hardened security boundary.
Use docker mode (or a VM) when running against untrusted models you do not control.
"""
from __future__ import annotations

import json
import os
import re
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
from functools import lru_cache

HARNESS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness.py")
MARK = "@@RESULT@@"

# ------------------------------------------------------------------ code extraction

_FENCE = re.compile(r"```(?:python|py|Python)?[ \t]*\n(.*?)```", re.S)


def extract_code(response: str, entry: str) -> str | None:
    """Return the code block that defines `entry` (or the best candidate), else None."""
    if not response:
        return None
    response = re.sub(r"<(thought|think|thinking)>.*?</\1>", "", response, flags=re.S | re.I)
    blocks = _FENCE.findall(response)
    for b in blocks:
        if re.search(rf"def\s+{re.escape(entry)}\s*\(", b):
            return b
    if blocks:
        return blocks[0]
    # unfenced reply
    if re.search(rf"def\s+{re.escape(entry)}\s*\(", response):
        return response
    # unterminated fence ("```python\n...")
    m = re.search(r"```(?:python|py)?[ \t]*\n(.*)$", response, re.S)
    return m.group(1) if m else None


# ------------------------------------------------------------------ execution


@lru_cache(maxsize=1)
def _can_unshare_net() -> bool:
    if not shutil.which("unshare"):
        return False
    try:
        r = subprocess.run(["unshare", "-rn", sys.executable, "-c", "print(1)"],
                           capture_output=True, timeout=5)
        return r.returncode == 0
    except Exception:
        return False


def _limits(timeout: int, mem_mb: int):
    def apply():
        os.setsid()
        resource.setrlimit(resource.RLIMIT_AS, (mem_mb << 20, mem_mb << 20))
        resource.setrlimit(resource.RLIMIT_CPU, (timeout + 2, timeout + 2))
        resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 20, 1 << 20))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        try:
            resource.setrlimit(resource.RLIMIT_NPROC, (64, 64))
        except Exception:
            pass
    return apply


def _kill_group(proc: subprocess.Popen):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def run_tests(code: str, entry: str, tests: list[dict], timeout: int = 10,
              mem_mb: int = 512, mode: str = "subprocess") -> dict:
    """Run `tests` against `code`. Returns the harness result dict plus 'timed_out'/'crashed'."""
    work = tempfile.mkdtemp(prefix="csb_")
    try:
        with open(os.path.join(work, "solution.py"), "w", encoding="utf-8") as f:
            f.write(code)
        with open(os.path.join(work, "spec.json"), "w") as f:
            json.dump({"entry": entry, "tests": tests}, f)
        if mode == "docker":
            shutil.copy(HARNESS, os.path.join(work, "harness.py"))
            cmd = ["docker", "run", "--rm", "--network", "none", "--memory", f"{mem_mb}m",
                   "--cpus", "1", "--pids-limit", "64", "--read-only", "--tmpfs", "/tmp",
                   "-v", f"{work}:/work", "-w", "/work", "python:3.12-slim",
                   "python", "-I", "/work/harness.py", "/work"]
            pre = None
        else:
            cmd = [sys.executable, "-I", HARNESS, work]
            if os.environ.get("CSB_NO_NET", "1") == "1" and _can_unshare_net():
                cmd = ["unshare", "-rn"] + cmd
            pre = _limits(timeout, mem_mb)
        env = {"PATH": "/usr/bin:/bin", "PYTHONHASHSEED": "0", "HOME": work, "LANG": "C.UTF-8"}
        proc = subprocess.Popen(cmd, cwd=work, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                preexec_fn=pre, start_new_session=(pre is None))
        try:
            out, err = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_group(proc)
            try:
                proc.communicate(timeout=2)
            except Exception:
                pass
            return {"stage": "timeout", "tests": [], "timed_out": True, "error": "wall-clock timeout"}
        finally:
            _kill_group(proc)
        text = out.decode("utf-8", "replace")
        idx = text.rfind(MARK)
        if idx < 0:
            return {"stage": "crash", "tests": [], "crashed": True,
                    "error": (err.decode("utf-8", "replace") or f"exit {proc.returncode}")[-300:]}
        res = json.loads(text[idx + len(MARK):].strip().splitlines()[0])
        return res
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ------------------------------------------------------------------ outcome taxonomy

OUTCOMES = ["pass", "no_code", "syntax_error", "missing_function", "runtime_error", "timeout",
            "requirement_violation", "logic_error", "sandbox_crash"]


def classify(res: dict | None) -> dict:
    """Map a harness result onto the error taxonomy used in the analysis.

    requirement_violation : code is valid and passes all *baseline* tests but fails at least one
                            *requirement-critical* test  -> the "silent hidden bug" scenario.
    logic_error           : fails baseline tests too (generally wrong solution).
    """
    if res is None:
        return {"outcome": "no_code", "n_tests": 0, "n_passed": 0, "n_critical_failed": 0}
    stage = res.get("stage")
    tests = res.get("tests", [])
    base = {"n_tests": len(tests), "n_passed": sum(t["ok"] for t in tests),
            "n_critical_failed": sum((not t["ok"]) and t["critical"] for t in tests)}
    if stage == "syntax_error":
        return {**base, "outcome": "syntax_error"}
    if stage in ("load_error",):
        return {**base, "outcome": "runtime_error"}
    if stage in ("load_timeout", "timeout"):
        return {**base, "outcome": "timeout"}
    if stage == "missing_function":
        return {**base, "outcome": "missing_function"}
    if stage == "crash":
        return {**base, "outcome": "sandbox_crash"}
    failed = [t for t in tests if not t["ok"]]
    if not failed:
        return {**base, "outcome": "pass"}
    if any(t["kind"] == "timeout" for t in failed):
        return {**base, "outcome": "timeout"}
    if all(t["kind"] == "error" for t in failed):
        return {**base, "outcome": "runtime_error"}
    baseline_ok = all(t["ok"] for t in tests if not t["critical"])
    if baseline_ok and any(t["critical"] for t in failed):
        return {**base, "outcome": "requirement_violation"}
    return {**base, "outcome": "logic_error"}
