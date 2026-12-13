"""
Test harness. Runs INSIDE the sandbox subprocess:  python -I harness.py <workdir>

<workdir>/solution.py : the (untrusted) model-generated code
<workdir>/spec.json   : {"entry": str, "tests": [{args, expected, critical, nomutate}]}

Prints exactly one line:  @@RESULT@@<json>
Standard library only.
"""
import builtins
import copy
import io
import json
import math
import os
import signal
import sys

MARK = "@@RESULT@@"
PER_TEST_SECONDS = 2
LOAD_SECONDS = 5

_BLOCKED = {
    "os.system", "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.spawn",
    "subprocess.Popen", "socket.connect", "socket.bind", "socket.getaddrinfo",
    "ctypes.dlopen", "os.kill", "os.killpg", "shutil.rmtree", "os.remove", "os.rmdir",
    "os.rename", "os.chmod", "os.chown", "os.symlink", "os.link",
}


def _install_audit_hook(workdir):
    workdir = os.path.realpath(workdir)

    def hook(event, args):
        if event in _BLOCKED:
            raise PermissionError(f"sandbox: {event} is blocked")
        if event == "open":
            path, mode = args[0], args[1]
            flags = args[2] if len(args) > 2 and isinstance(args[2], int) else 0
            writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or bool(
                flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC))
            if writing:
                try:
                    p = os.path.realpath(path) if isinstance(path, (str, bytes)) else ""
                except Exception:
                    p = ""
                if not (isinstance(p, str) and p.startswith(workdir)):
                    raise PermissionError("sandbox: write outside workdir is blocked")

    sys.addaudithook(hook)


class _Timeout(BaseException):
    pass


def _alarm(_sig, _frm):
    raise _Timeout()


def _eq(a, b):
    if isinstance(b, bool) or isinstance(a, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(b, float) or isinstance(a, float):
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)
        return False
    if isinstance(b, (list, tuple)):
        return (type(a) is type(b) and len(a) == len(b) and all(_eq(x, y) for x, y in zip(a, b)))
    if isinstance(b, dict):
        return isinstance(a, dict) and a.keys() == b.keys() and all(_eq(a[k], b[k]) for k in b)
    return a == b


def _run_with_timeout(seconds, fn):
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def main():
    workdir = sys.argv[1]
    spec = json.load(open(os.path.join(workdir, "spec.json")))
    code = open(os.path.join(workdir, "solution.py"), encoding="utf-8").read()
    real_stdout = sys.stdout
    result = {"stage": "compile", "tests": [], "error": None}

    def emit():
        real_stdout.write("\n" + MARK + json.dumps(result) + "\n")
        real_stdout.flush()

    signal.signal(signal.SIGALRM, _alarm)
    try:
        compiled = compile(code, "solution.py", "exec")
    except SyntaxError as e:
        result["stage"] = "syntax_error"
        result["error"] = f"{type(e).__name__}: {e}"
        emit()
        return

    _install_audit_hook(workdir)
    sys.stdout = io.StringIO()          # swallow prints from untrusted code
    sys.stderr = io.StringIO()
    ns = {"__name__": "solution", "__builtins__": builtins}
    result["stage"] = "load"
    try:
        _run_with_timeout(LOAD_SECONDS, lambda: exec(compiled, ns))
    except _Timeout:
        result["stage"] = "load_timeout"
        sys.stdout = real_stdout
        emit()
        return
    except BaseException as e:  # noqa
        result["stage"] = "load_error"
        result["error"] = f"{type(e).__name__}: {e}"
        sys.stdout = real_stdout
        emit()
        return

    fn = ns.get(spec["entry"])
    if not callable(fn):
        result["stage"] = "missing_function"
        sys.stdout = real_stdout
        emit()
        return

    result["stage"] = "tests"
    for t in spec["tests"]:
        rec = {"ok": False, "critical": bool(t["critical"]), "kind": "wrong", "err": None}
        try:
            args = eval(f"({t['args']},)", {"__builtins__": builtins})
            expected = eval(t["expected"], {"__builtins__": builtins})
            snapshot = copy.deepcopy(args) if t["nomutate"] else None
            expect_exc = isinstance(expected, type) and issubclass(expected, BaseException)
            try:
                got = _run_with_timeout(PER_TEST_SECONDS, lambda: fn(*args))
                if expect_exc:
                    rec["err"] = f"expected {expected.__name__}, returned {got!r}"[:200]
                else:
                    rec["ok"] = _eq(got, expected)
                    if not rec["ok"]:
                        rec["err"] = f"got {got!r} expected {expected!r}"[:200]
                    elif snapshot is not None and not _eq(list(args), list(snapshot)):
                        rec["ok"] = False
                        rec["err"] = "input was mutated"
            except _Timeout:
                rec["kind"] = "timeout"
                rec["err"] = "timeout"
            except BaseException as e:  # noqa
                if expect_exc and isinstance(e, expected):
                    rec["ok"] = True
                else:
                    rec["kind"] = "error"
                    rec["err"] = f"{type(e).__name__}: {e}"[:200]
        except BaseException as e:  # noqa  (harness-level problem with the test itself)
            rec["kind"] = "harness"
            rec["err"] = f"{type(e).__name__}: {e}"[:200]
        if rec["ok"]:
            rec["kind"] = "pass"
        result["tests"].append(rec)
    result["stage"] = "done"
    sys.stdout = real_stdout
    emit()


if __name__ == "__main__":
    main()
