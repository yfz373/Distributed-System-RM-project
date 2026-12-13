# CS-Bench: a fault-tolerant distributed pipeline for evaluating code-switched programming prompts

COMP6705001 Distributed Systems - final project.

**Research question.** Does mixing English with Indonesian or Somali in a programming instruction reduce the
functional correctness of LLM-generated code, and which requirement types (negation, conditions,
numeric limits) are most vulnerable?

**Distributed-systems contribution.** Evaluating *tasks x language conditions x models* needs thousands of
slow, failure-prone LLM calls plus untrusted code execution. We built a lease-based coordinator/worker
system that does this at scale, survives crashes, and is reproducible.

## Contents of the benchmark
| | |
|---|---|
| tasks | 100 Python tasks, 25 each of `NEG` (negation), `COND` (conditionals), `NUM` (numeric limits), `PLAIN` (control) |
| tests | 344 unit tests, 176 of them *requirement-critical* (fail if the constraint is ignored) |
| conditions | `en`, `cs_id`, `cs_so` (300 base prompts) + `cs_id_norm`, `cs_so_norm` (normalise-to-English strategy) = **500 generations per model** |
| code-mixing | mean share of tokens not in the English version: `cs_id` 0.73, `cs_so` 0.78 (requirement words in the native language, technical terms in English) |

Files: `data/tasks.json`, `data/prompts.jsonl`, `data/dataset_stats.json` (regenerate: `make dataset`).
**The Indonesian and Somali sentences must be reviewed by native speakers** - see `docs/NATIVE_REVIEW.md`.

## Architecture
```
                 +----------------------+   HTTP/JSON + shared token
                 |     Coordinator      |<---------------------------+
  tasks x        |  SQLite (WAL) state: |   register / lease /       |
  variants x --> |  jobs, leases,       |   heartbeat / complete /   |
  models         |  results, counters   |   fail                     |
                 |  reaper thread       |                            |
                 +----------+-----------+                  +---------+--------+   (N processes / machines)
                            | lease(job)                   |     Worker       |
                            +----------------------------->| 1 normalise (LLM)|  optional
                                                           | 2 generate (LLM) |
                                                           | 3 sandbox tests  |--> rlimits, no network,
                                                           | 4 POST result    |    audit hook, process group
                                                           +------------------+
```
Mechanisms (and the course topic each demonstrates):

| Mechanism | Where | Topic |
|---|---|---|
| Pull-based **lease** scheduling, heartbeats, TTL expiry | `store.py` | failure detection, work distribution |
| **At-least-once execution + idempotent completion** (first result wins, duplicates counted, late results accepted) | `store.complete` | exactly-once *effects*, idempotency |
| **Retries with exponential backoff + jitter**, dead-letter queue | `store._requeue_or_kill` | fault tolerance, retry storms |
| **Speculative execution** of stragglers (backup tasks) | `store._speculative` | tail latency, MapReduce |
| **Durable state / checkpoint-resume** (kill coordinator, restart on same DB) | SQLite WAL | crash recovery |
| Coordinator-only timestamps (no clock sync needed) | `store.py` | time in distributed systems |
| **Capability routing** (`--models`) and **per-model concurrency cap** (back-pressure to API rate limits) | `lease()` | heterogeneous nodes, flow control |
| Worker reconnect with backoff, shared-secret auth | `worker.py`, `coordinator.py` | partial failure, security |
| Sandboxed execution of untrusted code | `sandbox.py` | isolation |

Consistency choice: the coordinator is a single durable leader (CP-style: it never hands out inconsistent state; if it
is down, workers wait and resume). It is a single point of *availability* failure; replicating it with Raft is the
natural extension (not implemented).

## Quick start
```bash
pip install -r requirements.txt
make test                         # 117 tests
make mock-run analyze-mock        # full pipeline with the SIMULATED model (no API key needed)
make scale chaos                  # scalability + fault-injection experiments
```
### The real experiment (needs API keys or a local model)
```bash
export ANTHROPIC_API_KEY=...          # and/or OPENAI_API_KEY=...
# local & free option: install Ollama, `ollama pull qwen2.5-coder:7b`
python -m csbench.run --workers 8 --rps 2 --db results/real.db \
   --models anthropic:claude-haiku-5-5,anthropic:claude-sonnet-5-5,ollama:qwen2.5-coder:7b
python -m csbench.analyze --db results/real.db --out results/analysis_real
```
Check current model names in the provider docs. Cost: 500 generations x ~300 tokens per model (+ 200 normalisation
calls) - small. Temperature is 0 (automatically dropped if the API rejects it). Multi-machine: run
`python -m csbench.coordinator --host 0.0.0.0 --token SECRET ...` on one host and
`python -m csbench.worker --coordinator http://HOST:8765 --token SECRET` on others.
If a run is interrupted, re-run the same command: finished jobs are kept, the rest resume.

## What has been validated (all in `results/`)
| Evidence | Result |
|---|---|
| Unit/integration tests (`make test`) | 117 pass: all 100 reference solutions, sandbox (timeouts, syntax errors, exec/socket/file-write blocking, memory bomb), lease/retry/dead-letter/speculation semantics, statistics helpers, end-to-end run |
| Full simulated run, 3 models x 500 = 1500 jobs, 4 workers | all 1500 done; run was interrupted once and resumed - 4 orphaned leases were reclaimed |
| `chaos_report.json` (200 jobs) | 16 worker SIGKILLs + 1 coordinator SIGKILL (3 s outage) + 15% injected LLM 503s -> **0 lost, 0 double-recorded, 0 outcome mismatches** vs clean run; 66 retries, 11 lease expirations; 2.3x slowdown |
| `scaling.json`, `fig_scaling.png` (150 jobs, 0.25 s mean LLM latency) | speedup 1.9 / 3.8 / 6.5 / 7.9 for 2 / 4 / 8 / 16 workers. Saturation is caused by the **1-CPU** test machine (sandbox step is CPU-bound, ~40 ms/job); re-run on a multi-core machine for the report |
| Analysis code | on simulated data it recovers the planted ordering (Somali > Indonesian drop; NEG/NUM > COND > PLAIN) |

### IMPORTANT - what has *not* been done
* **No real LLM has been evaluated yet.** `results/analysis_SIMULATED/` comes from a simulator whose language
  penalties were planted by us; it demonstrates that the pipeline and statistics work, **not** that code-switching hurts.
  Your real findings come from `make real-run`.
* Docker mode (`--sandbox docker`) and `docker-compose.yml` were written but could not be tested (no Docker here).
* Subprocess sandboxing is defence-in-depth for benchmark code, not a hardened security boundary.
* Somali/Indonesian prompts need native-speaker review (`docs/NATIVE_REVIEW.md`).

## Analysis outputs (`csbench.analyze`)
pass@1 with Wilson 95% CI; change vs English with paired-bootstrap CI and exact McNemar test (Holm-corrected across
model comparisons); same split per requirement category; error taxonomy
(`syntax_error, missing_function, runtime_error, timeout, logic_error, requirement_violation`) where
`requirement_violation` = *passes all baseline tests but fails a requirement-critical one* - the "valid code, silently wrong"
case from the proposal; recovery fraction of the normalise-to-English strategy.

## Layout
```
csbench/  tasks_data prompts llm mock_llm sandbox harness store coordinator worker run analyze
scripts/  scale_experiment.py chaos_test.py        tests/test_all.py        data/  results/  docs/
```
