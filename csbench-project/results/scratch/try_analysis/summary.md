> **SIMULATED DATA** - at least one model is `mock:*`. The language effects below were *planted* in the simulator; this file validates the analysis code, not the research hypothesis.

# Analysis summary

## pass@1 (all tests of a task must pass)

| model       | variant    |   n |   pass_rate |   ci_lo |   ci_hi |   mean_test_frac |
|:------------|:-----------|----:|------------:|--------:|--------:|-----------------:|
| mock:medium | cs_id      |  10 |         0.8 |   0.49  |   0.943 |            0.85  |
| mock:medium | cs_id_norm |  10 |         0.8 |   0.49  |   0.943 |            0.85  |
| mock:medium | cs_so      |  10 |         0.7 |   0.397 |   0.892 |            0.783 |
| mock:medium | cs_so_norm |  10 |         0.9 |   0.596 |   0.982 |            0.95  |
| mock:medium | en         |  10 |         0.9 |   0.596 |   0.982 |            0.95  |

## Change vs reference condition (pooled over models)

| category   | comparison        |   n |   rate_a |   rate_b |   delta_pp |   ci_lo_pp |   ci_hi_pp |   p_mcnemar |
|:-----------|:------------------|----:|---------:|---------:|-----------:|-----------:|-----------:|------------:|
| ALL        | en->cs_id         |  10 |      0.9 |      0.8 |        -10 |        -30 |          0 |         1   |
| ALL        | en->cs_so         |  10 |      0.9 |      0.7 |        -20 |        -50 |          0 |         0.5 |
| ALL        | cs_id->cs_id_norm |  10 |      0.8 |      0.8 |          0 |          0 |          0 |         1   |
| ALL        | cs_so->cs_so_norm |  10 |      0.7 |      0.9 |         20 |          0 |         50 |         0.5 |
| NEG        | en->cs_id         |  10 |      0.9 |      0.8 |        -10 |        -30 |          0 |         1   |
| NEG        | en->cs_so         |  10 |      0.9 |      0.7 |        -20 |        -50 |          0 |         0.5 |
| NEG        | cs_id->cs_id_norm |  10 |      0.8 |      0.8 |          0 |          0 |          0 |         1   |
| NEG        | cs_so->cs_so_norm |  10 |      0.7 |      0.9 |         20 |          0 |         50 |         0.5 |

## Per-model change vs reference (Holm-corrected p)

| model       | comparison        |   delta_pp |   ci_lo_pp |   ci_hi_pp |   p_mcnemar |   p_holm |
|:------------|:------------------|-----------:|-----------:|-----------:|------------:|---------:|
| mock:medium | en->cs_id         |        -10 |        -30 |          0 |         1   |        1 |
| mock:medium | en->cs_so         |        -20 |        -50 |          0 |         0.5 |        1 |
| mock:medium | cs_id->cs_id_norm |          0 |          0 |          0 |         1   |        1 |
| mock:medium | cs_so->cs_so_norm |         20 |          0 |         50 |         0.5 |        1 |

## Error taxonomy (share of generations)

| variant    |   logic_error |   missing_function |   pass |   requirement_violation |
|:-----------|--------------:|-------------------:|-------:|------------------------:|
| cs_id      |           0.2 |                0   |    0.8 |                     0   |
| cs_id_norm |           0.2 |                0   |    0.8 |                     0   |
| cs_so      |           0.1 |                0.1 |    0.7 |                     0.1 |
| cs_so_norm |           0.1 |                0   |    0.9 |                     0   |
| en         |           0.1 |                0   |    0.9 |                     0   |

## Normalise-to-English recovery

| model       | lang   |   en |   cs |   cs_norm |   drop_pp |   recovered_pp |   recovery_frac |
|:------------|:-------|-----:|-----:|----------:|----------:|---------------:|----------------:|
| mock:medium | id     |  0.9 |  0.8 |       0.8 |        10 |              0 |               0 |
| mock:medium | so     |  0.9 |  0.7 |       0.9 |        20 |             20 |               1 |
| ALL         | id     |  0.9 |  0.8 |       0.8 |        10 |              0 |               0 |
| ALL         | so     |  0.9 |  0.7 |       0.9 |        20 |             20 |               1 |

## Pipeline

```json
{
 "jobs_done": 50,
 "dead_letters": 0,
 "mean_llm_ms": 78.99154663085938,
 "mean_total_ms": 100.60574054718018,
 "tokens_in": 6466,
 "tokens_out": 1694,
 "counters": {}
}
```