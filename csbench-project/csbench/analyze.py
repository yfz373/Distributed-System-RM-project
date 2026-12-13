"""
Analysis of a finished run.

  python -m csbench.analyze --db results/run.db --out results/analysis

Statistics
  * pass@1 per model x variant with 95% Wilson score interval
  * drop vs English (percentage points) with 95% paired bootstrap CI (resampling tasks)
  * exact two-sided McNemar test on the discordant task pairs, Holm-corrected across comparisons
  * the same split by requirement category (NEG / COND / NUM / PLAIN)
  * error taxonomy per variant; recovery rate of the "normalise to English" strategy
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sqlite3

import numpy as np
import pandas as pd

CATS = ["NEG", "COND", "NUM", "PLAIN"]
BASE = ["cs_id", "cs_so"]


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def mcnemar_exact(b, c):
    """two-sided exact binomial test on discordant pairs (b = A only, c = B only)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def holm(pvals):
    order = np.argsort(pvals)
    m = len(pvals)
    adj = np.empty(m)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * pvals[i])
        adj[i] = min(1.0, run)
    return adj


def paired_delta(df, a, b, rng, n_boot=2000):
    """pass-rate(b) - pass-rate(a) over tasks present in both, with bootstrap CI and McNemar p."""
    pa = df[df.variant == a].set_index("task_id").passed
    pb = df[df.variant == b].set_index("task_id").passed
    ids = pa.index.intersection(pb.index)
    x, y = pa.loc[ids].values, pb.loc[ids].values
    n = len(ids)
    if n == 0:
        return None
    d = y.mean() - x.mean()
    idx = rng.integers(0, n, size=(n_boot, n))
    boots = y[idx].mean(1) - x[idx].mean(1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    bb = int(((x == 1) & (y == 0)).sum())
    cc = int(((x == 0) & (y == 1)).sum())
    return {"n": n, "rate_a": x.mean(), "rate_b": y.mean(), "delta_pp": 100 * d,
            "ci_lo_pp": 100 * lo, "ci_hi_pp": 100 * hi, "a_only": bb, "b_only": cc,
            "p_mcnemar": mcnemar_exact(bb, cc)}


def load(db):
    con = sqlite3.connect(db)
    df = pd.read_sql_query("SELECT * FROM results", con)
    dead = pd.read_sql_query("SELECT model, variant, COUNT(*) n FROM jobs WHERE state='dead' GROUP BY 1,2", con)
    ctr = dict(con.execute("SELECT name, value FROM counters").fetchall())
    return df, dead, ctr


def analyse(db, out):
    os.makedirs(out, exist_ok=True)
    df, dead, ctr = load(db)
    rng = np.random.default_rng(0)
    simulated = df.model.str.startswith("mock:").any()
    models = sorted(df.model.unique())

    # ---- pass@1 table
    rows = []
    for (m, v), g in df.groupby(["model", "variant"]):
        k, n = int(g.passed.sum()), len(g)
        lo, hi = wilson(k, n)
        rows.append({"model": m, "variant": v, "n": n, "pass_rate": k / n, "ci_lo": lo, "ci_hi": hi,
                     "mean_test_frac": float((g.n_passed / g.n_tests.clip(lower=1)).mean())})
    t_pass = pd.DataFrame(rows)
    t_pass.to_csv(f"{out}/pass_rates.csv", index=False)

    # ---- deltas vs English: overall and by category
    drows = []
    for m in models + ["ALL"]:
        dm = df if m == "ALL" else df[df.model == m]
        for cat in ["ALL"] + CATS:
            dc = dm if cat == "ALL" else dm[dm.category == cat]
            for v in BASE + ["cs_id_norm", "cs_so_norm"]:
                ref = "en" if v in BASE else v.replace("_norm", "")
                lab = f"{ref}->{v}"
                if m == "ALL":     # pooled: treat (model,task) as the paired unit
                    dd = dc.assign(task_id=dc.model + "/" + dc.task_id)
                else:
                    dd = dc
                r = paired_delta(dd, ref, v, rng)
                if r:
                    drows.append({"model": m, "category": cat, "comparison": lab, **r})
    t_delta = pd.DataFrame(drows)
    mask = t_delta.model != "ALL"
    t_delta["p_holm"] = np.nan
    if mask.any():
        t_delta.loc[mask, "p_holm"] = holm(t_delta.loc[mask, "p_mcnemar"].values)
    t_delta.to_csv(f"{out}/deltas_vs_reference.csv", index=False)

    # ---- taxonomy
    tax = (df.groupby(["variant", "outcome"]).size().unstack(fill_value=0))
    tax = tax.div(tax.sum(axis=1), axis=0)
    tax.to_csv(f"{out}/error_taxonomy.csv")

    # ---- normalisation recovery:  (norm - cs) / (en - cs)
    rec = []
    for m in models + ["ALL"]:
        dm = df if m == "ALL" else df[df.model == m]
        r = dm.groupby("variant").passed.mean()
        for lang in ["id", "so"]:
            en, cs, nm = r.get("en"), r.get(f"cs_{lang}"), r.get(f"cs_{lang}_norm")
            if None in (en, cs, nm):
                continue
            rec.append({"model": m, "lang": lang, "en": en, "cs": cs, "cs_norm": nm,
                        "drop_pp": 100 * (en - cs), "recovered_pp": 100 * (nm - cs),
                        "recovery_frac": (nm - cs) / (en - cs) if en - cs > 1e-9 else float("nan")})
    t_rec = pd.DataFrame(rec)
    t_rec.to_csv(f"{out}/normalisation_recovery.csv", index=False)

    # ---- performance stats of the pipeline itself
    perf = {"jobs_done": len(df), "dead_letters": int(dead.n.sum()) if len(dead) else 0,
            "mean_llm_ms": float(df.llm_ms.mean()), "mean_total_ms": float(df.total_ms.mean()),
            "tokens_in": int(df.tokens_in.sum()), "tokens_out": int(df.tokens_out.sum()),
            "counters": ctr}
    json.dump(perf, open(f"{out}/pipeline_stats.json", "w"), indent=1)

    figures(df, t_pass, t_delta, tax, out)
    write_md(out, t_pass, t_delta, tax, t_rec, perf, simulated)
    return t_pass, t_delta


def figures(df, t_pass, t_delta, tax, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    order = [v for v in ["en", "cs_id", "cs_so", "cs_id_norm", "cs_so_norm"] if v in set(t_pass.variant)]
    models = sorted(t_pass.model.unique())
    fig, ax = plt.subplots(figsize=(8, 4))
    w = 0.8 / len(models)
    for i, m in enumerate(models):
        s = t_pass[t_pass.model == m].set_index("variant").reindex(order)
        ax.bar(np.arange(len(order)) + i * w, s.pass_rate, w, label=m,
               yerr=[(s.pass_rate - s.ci_lo).clip(lower=0), (s.ci_hi - s.pass_rate).clip(lower=0)], capsize=2)
    ax.set_xticks(np.arange(len(order)) + w * (len(models) - 1) / 2)
    ax.set_xticklabels(order)
    ax.set_ylabel("pass@1")
    ax.set_ylim(0, 1.05)
    ax.legend(fontsize=7)
    ax.set_title("Functional correctness by prompt language condition (95% Wilson CI)")
    fig.tight_layout(); fig.savefig(f"{out}/fig_pass_rates.png", dpi=150); plt.close(fig)

    d = t_delta[(t_delta.model == "ALL") & (t_delta.comparison.isin(["en->cs_id", "en->cs_so"]))]
    fig, ax = plt.subplots(figsize=(6, 3.5))
    piv = d.pivot(index="category", columns="comparison", values="delta_pp").reindex(["ALL"] + CATS)
    err_lo = d.pivot(index="category", columns="comparison", values="ci_lo_pp").reindex(piv.index)
    err_hi = d.pivot(index="category", columns="comparison", values="ci_hi_pp").reindex(piv.index)
    for i, c in enumerate(piv.columns):
        ax.bar(np.arange(len(piv)) + i * 0.38, piv[c], 0.38, label=c,
               yerr=[(piv[c] - err_lo[c]).clip(lower=0), (err_hi[c] - piv[c]).clip(lower=0)], capsize=2)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xticks(np.arange(len(piv)) + 0.19); ax.set_xticklabels(piv.index)
    ax.set_ylabel("change in pass@1 vs English (pp)")
    ax.set_title("Which requirement types are most vulnerable?")
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(f"{out}/fig_category_deltas.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 3.8))
    tax.reindex(order).plot(kind="bar", stacked=True, ax=ax, colormap="tab20")
    ax.set_ylabel("share of generations"); ax.legend(fontsize=7, bbox_to_anchor=(1, 1))
    ax.set_title("Error taxonomy by condition"); plt.xticks(rotation=0)
    fig.tight_layout(); fig.savefig(f"{out}/fig_error_taxonomy.png", dpi=150); plt.close(fig)


def write_md(out, t_pass, t_delta, tax, t_rec, perf, simulated):
    L = []
    if simulated:
        L += ["> **SIMULATED DATA** - at least one model is `mock:*`. The language effects below were "
              "*planted* in the simulator; this file validates the analysis code, not the research hypothesis.\n"]
    L += ["# Analysis summary\n", "## pass@1 (all tests of a task must pass)\n",
          t_pass.round(3).to_markdown(index=False), "\n## Change vs reference condition (pooled over models)\n"]
    d = t_delta[(t_delta.model == "ALL")][["category", "comparison", "n", "rate_a", "rate_b", "delta_pp",
                                           "ci_lo_pp", "ci_hi_pp", "p_mcnemar"]]
    L += [d.round(3).to_markdown(index=False), "\n## Per-model change vs reference (Holm-corrected p)\n"]
    d = t_delta[(t_delta.model != "ALL") & (t_delta.category == "ALL")][
        ["model", "comparison", "delta_pp", "ci_lo_pp", "ci_hi_pp", "p_mcnemar", "p_holm"]]
    L += [d.round(4).to_markdown(index=False), "\n## Error taxonomy (share of generations)\n",
          tax.round(3).to_markdown(), "\n## Normalise-to-English recovery\n"]
    L += [t_rec.round(3).to_markdown(index=False) if len(t_rec) else "n/a", "\n## Pipeline\n",
          "```json\n" + json.dumps(perf, indent=1) + "\n```"]
    open(f"{out}/summary.md", "w").write("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--out", default="results/analysis")
    a = ap.parse_args()
    analyse(a.db, a.out)
    print("wrote", a.out)
