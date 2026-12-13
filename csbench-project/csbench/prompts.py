"""
Prompt construction.

Experimental conditions ("variants")
  en          English instruction
  cs_id       English/Indonesian code-switched instruction
  cs_so       English/Somali code-switched instruction
  cs_id_norm  cs_id, first rewritten into neutral English by the *same* model, then solved
  cs_so_norm  cs_so, first rewritten into neutral English by the same model, then solved

The scaffold (function signature + output-format rule) is identical and English in all
conditions, so the only thing that changes between conditions is the requirement sentence.
"""
from __future__ import annotations

import json
import re

from .tasks_data import TASKS, Task

BASE_VARIANTS = ["en", "cs_id", "cs_so"]
NORM_VARIANTS = ["cs_id_norm", "cs_so_norm"]
VARIANTS = BASE_VARIANTS + NORM_VARIANTS
LANG_NAME = {"cs_id": "Indonesian", "cs_so": "Somali"}

SCAFFOLD = ("\n\nUse exactly this function signature:\n```python\n{sig}:\n    ...\n```\n"
            "Reply with only the complete Python function in a single ```python code block.")

NORMALIZE_PREFIX = "The following programming request is written in a mix of English and"
NORMALIZE_TEMPLATE = (
    NORMALIZE_PREFIX + " {lang}. Rewrite it as one clear, unambiguous request in plain English. "
    "Preserve every constraint exactly - especially negations (not, don't, except), conditions "
    "(if / otherwise), and numbers or limits (at least, at most, exactly, more than). "
    "Keep code identifiers, quoted values and literals unchanged. "
    "Output only the rewritten request.\n\nRequest:\n{text}")

_FIELD = {"en": "en", "cs_id": "idn", "cs_so": "so"}


def base_variant(variant: str) -> str:
    return variant[:-5] if variant.endswith("_norm") else variant


def is_norm(variant: str) -> bool:
    return variant.endswith("_norm")


def instruction(task: Task, variant: str) -> str:
    return getattr(task, _FIELD[base_variant(variant)])


def generation_prompt(task_or_sig, text: str) -> str:
    sig = task_or_sig.sig if hasattr(task_or_sig, "sig") else task_or_sig
    return text + SCAFFOLD.format(sig=sig)


def normalization_prompt(text: str, variant: str) -> str:
    return NORMALIZE_TEMPLATE.format(lang=LANG_NAME[base_variant(variant)], text=text)


def clean_normalized(text: str) -> str:
    """Strip quotes / 'Request:' prefix that chat models sometimes add."""
    t = re.sub(r"<(thought|think|thinking)>.*?</\1>", "", text or "", flags=re.S | re.I).strip()
    t = re.sub(r"^(rewritten request|request|rewritten)\s*:\s*", "", t, flags=re.I)
    if len(t) > 1 and t[0] in "\"“'" and t[-1] in "\"”'":
        t = t[1:-1].strip()
    return t


def job_payload(task: Task, variant: str) -> dict:
    """Everything a worker needs to execute one (task, variant) job (model is added by the coordinator)."""
    text = instruction(task, variant)
    return {
        "task_id": task.id, "variant": variant, "entry": task.entry, "sig": task.sig,
        "instruction": text, "norm": is_norm(variant),
        "lang": LANG_NAME.get(base_variant(variant)),
        "tests": task.tests, "cat": task.cat,
    }


# ---------------------------------------------------------------- dataset export / stats

def _tokens(s: str) -> list[str]:
    return re.findall(r"[A-Za-z][A-Za-z'\-]*", s.lower())


def foreign_ratio(task: Task, variant: str) -> float:
    """Share of word tokens in the code-switched instruction that do not occur in the English
    instruction nor in the code signature: a cheap proxy for the degree of code-mixing."""
    if variant == "en":
        return 0.0
    en_vocab = set(_tokens(task.en)) | set(_tokens(task.sig)) | set(_tokens(task.solution))
    toks = _tokens(instruction(task, variant))
    return sum(t not in en_vocab for t in toks) / max(1, len(toks))


def export(out_dir: str = "data") -> dict:
    import os
    os.makedirs(out_dir, exist_ok=True)
    tasks = [{"id": t.id, "category": t.cat, "entry": t.entry, "signature": t.sig,
              "reference_solution": t.solution, "tests": t.tests,
              "en": t.en, "cs_id": t.idn, "cs_so": t.so} for t in TASKS]
    with open(f"{out_dir}/tasks.json", "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=1)
    n = 0
    with open(f"{out_dir}/prompts.jsonl", "w", encoding="utf-8") as f:
        for t in TASKS:
            for v in BASE_VARIANTS:
                f.write(json.dumps({"prompt_id": f"{t.id}-{v}", "task_id": t.id, "variant": v,
                                    "category": t.cat,
                                    "prompt": generation_prompt(t, instruction(t, v)),
                                    "foreign_ratio": round(foreign_ratio(t, v), 3)},
                                   ensure_ascii=False) + "\n")
                n += 1
    from collections import Counter
    stats = {"tasks": len(TASKS), "per_category": dict(Counter(t.cat for t in TASKS)),
             "base_prompts": n, "normalised_conditions_per_task": len(NORM_VARIANTS),
             "total_conditions_per_model": len(TASKS) * len(VARIANTS),
             "mean_foreign_ratio": {v: round(sum(foreign_ratio(t, v) for t in TASKS) / len(TASKS), 3)
                                    for v in BASE_VARIANTS},
             "tests_total": sum(len(t.tests) for t in TASKS),
             "critical_tests_total": sum(x["critical"] for t in TASKS for x in t.tests)}
    with open(f"{out_dir}/dataset_stats.json", "w") as f:
        json.dump(stats, f, indent=1)
    return stats


if __name__ == "__main__":
    print(json.dumps(export(), indent=1))
