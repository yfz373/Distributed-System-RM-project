"""
SIMULATED LLM ("mock:strong|medium|weak").

!!! Results produced with this backend are NOT scientific findings. !!!
The mock returns the reference solution with a probability that is *planted* by us
(base skill per model minus a penalty per language variant and requirement category); otherwise it
returns a mutated / broken program. It exists to
  (1) test the distributed pipeline end-to-end without API cost,
  (2) test the statistics code (does it recover the planted effect?), and
  (3) provide deterministic outputs for the fault-injection experiment.

Outputs are deterministic per (model, task, variant) so that retries / duplicate executions are
idempotent. Optional env vars:
  CSB_MOCK_LATENCY    mean latency in seconds (log-normal), default 0.05
  CSB_MOCK_FAIL_RATE  probability of a transient 503 error per call, default 0
"""
from __future__ import annotations

import hashlib
import math
import os
import random
import re
import time

from .llm import LLMError
from .prompts import NORMALIZE_PREFIX, VARIANTS, BASE_VARIANTS, instruction, base_variant
from .tasks_data import TASKS

BASE = {"strong": 0.97, "medium": 0.90, "weak": 0.72}
PENALTY = {   # planted drop in P(correct) relative to English
    "cs_id": {"NEG": 0.15, "COND": 0.08, "NUM": 0.12, "PLAIN": 0.03},
    "cs_so": {"NEG": 0.28, "COND": 0.16, "NUM": 0.24, "PLAIN": 0.08},
}
LOSSY_NORMALISATION = 0.25   # chance the simulated "translator" returns the text unchanged

_MUTATIONS = [
    (r"<=", "<"), (r">=", ">"), (r" < ", " <= "), (r" > ", " >= "), (r"==", "!="), (r"!=", "=="),
    (r"\bnot in\b", "in"), (r"\bis not\b", "is"), (r"\bnot ", ""), (r"\band\b", "or"),
    (r"reverse=True", "reverse=False"), (r"sorted\(set\(", "sorted(("), (r"\+ 1\b", "+ 2"),
    (r"\[:-1\]", "[:]"), (r"\bmax\(", "min("), (r"\bmin\(", "max("), (r" \* 0\.8", " * 0.9"),
    (r"\bsorted\(", "list("), (r"\[::-1\]", "[:]"), (r"range\(1, ", "range(0, "), (r"\b3\b", "2"),
    (r"\b2\b", "3"), (r"\b10\b", "9"), (r"\b5\b", "4"),
]


def _u(*parts) -> float:
    h = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return int.from_bytes(h[:8], "big") / 2**64


def _build_index():
    idx = {}
    for t in TASKS:
        for v in BASE_VARIANTS:
            idx[instruction(t, v)] = (t, v)
    return idx


class MockBackend:
    def __init__(self):
        self.index = _build_index()
        self.by_entry = {t.entry: t for t in TASKS}
        self.lat = float(os.environ.get("CSB_MOCK_LATENCY", "0.05"))
        self.fail = float(os.environ.get("CSB_MOCK_FAIL_RATE", "0"))

    def _sleep(self):
        if self.lat > 0:
            time.sleep(self.lat * math.exp(random.gauss(-0.125, 0.5)))
        if self.fail and random.random() < self.fail:
            raise LLMError("HTTP 503: simulated transient failure", retryable=True)

    def complete(self, prompt, *, model, max_tokens=1024, timeout=60.0):
        self._sleep()
        if prompt.startswith(NORMALIZE_PREFIX):
            text = prompt.split("Request:\n", 1)[1]
            hit = self.index.get(text)
            if hit and _u("norm", model, hit[0].id, hit[1]) >= LOSSY_NORMALISATION:
                return hit[0].en, {"in": len(prompt) // 4, "out": len(hit[0].en) // 4}
            return text, {"in": len(prompt) // 4, "out": len(text) // 4}
        entry = re.search(r"def\s+(\w+)\s*\(", prompt).group(1)
        task = self.by_entry[entry]
        text = prompt.split("\n\nUse exactly this function signature", 1)[0]
        _, variant = self.index.get(text, (task, "en"))
        p = BASE[model] - PENALTY.get(variant, {}).get(task.cat, 0.0)
        code = task.solution
        if _u("coin", model, task.id) >= p:   # coupled across conditions: same task = same difficulty
            code = self._break(task, model, variant)
        out = f"```python\n{code}\n```"
        return out, {"in": len(prompt) // 4, "out": len(out) // 4}

    def _break(self, task, model, variant):
        r = _u("mode", model, task.id, variant)
        if r < 0.08:    # truncated -> syntax error
            return task.solution[: max(8, len(task.solution) // 2)] + " ("
        if r < 0.14:    # wrong function name
            return task.solution.replace(task.entry, task.entry + "_impl", 1)
        if r < 0.18:    # crash at call time
            return task.sig + ":\n    raise RuntimeError('boom')"
        cands = [(a, b) for a, b in _MUTATIONS if re.search(a, task.solution.split("\n", 1)[-1] if "\n" in task.solution else task.solution.split(":", 1)[-1])]
        if not cands:
            return task.sig + ":\n    return None"
        a, b = cands[int(_u("mut", model, task.id, variant) * len(cands))]
        head, sep, body = task.solution.partition("\n") if "\n" in task.solution else task.solution.partition(":")
        mutated = head + sep + re.sub(a, b, body, count=1)
        try:
            compile(mutated, "m", "exec")
            return mutated
        except SyntaxError:
            return task.sig + ":\n    return None"
