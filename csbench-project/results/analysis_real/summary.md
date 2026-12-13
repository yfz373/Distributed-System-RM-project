# Analysis summary

## pass@1 (all tests of a task must pass)

| model                        | variant    |   n |   pass_rate |   ci_lo |   ci_hi |   mean_test_frac |
|:-----------------------------|:-----------|----:|------------:|--------:|--------:|-----------------:|
| compat:gemini-3.5-flash-lite | cs_id      | 100 |        0.96 |   0.902 |   0.984 |            0.988 |
| compat:gemini-3.5-flash-lite | cs_id_norm | 100 |        0.98 |   0.93  |   0.994 |            0.989 |
| compat:gemini-3.5-flash-lite | cs_so      | 100 |        0.98 |   0.93  |   0.994 |            0.993 |
| compat:gemini-3.5-flash-lite | cs_so_norm | 100 |        1    |   0.963 |   1     |            1     |
| compat:gemini-3.5-flash-lite | en         | 100 |        0.99 |   0.946 |   0.998 |            0.997 |
| compat:gemma-4-26b-a4b-it    | cs_id      | 100 |        0.98 |   0.93  |   0.994 |            0.985 |
| compat:gemma-4-26b-a4b-it    | cs_id_norm | 100 |        0.97 |   0.915 |   0.99  |            0.978 |
| compat:gemma-4-26b-a4b-it    | cs_so      | 100 |        0.99 |   0.946 |   0.998 |            0.99  |
| compat:gemma-4-26b-a4b-it    | cs_so_norm | 100 |        0.98 |   0.93  |   0.994 |            0.98  |
| compat:gemma-4-26b-a4b-it    | en         | 100 |        0.99 |   0.946 |   0.998 |            0.99  |

## Change vs reference condition (pooled over models)

| category   | comparison        |   n |   rate_a |   rate_b |   delta_pp |   ci_lo_pp |   ci_hi_pp |   p_mcnemar |
|:-----------|:------------------|----:|---------:|---------:|-----------:|-----------:|-----------:|------------:|
| ALL        | en->cs_id         | 200 |    0.99  |    0.97  |       -2   |       -4.5 |      -0.5  |       0.125 |
| ALL        | en->cs_so         | 200 |    0.99  |    0.985 |       -0.5 |       -2   |       1    |       1     |
| ALL        | cs_id->cs_id_norm | 200 |    0.97  |    0.975 |        0.5 |       -1.5 |       2.5  |       1     |
| ALL        | cs_so->cs_so_norm | 200 |    0.985 |    0.99  |        0.5 |       -1   |       2.5  |       1     |
| NEG        | en->cs_id         |  50 |    0.96  |    0.94  |       -2   |       -6   |       0    |       1     |
| NEG        | en->cs_so         |  50 |    0.96  |    0.96  |        0   |       -6   |       6    |       1     |
| NEG        | cs_id->cs_id_norm |  50 |    0.94  |    0.96  |        2   |        0   |       6    |       1     |
| NEG        | cs_so->cs_so_norm |  50 |    0.96  |    0.98  |        2   |       -4   |       8.05 |       1     |
| COND       | en->cs_id         |  50 |    1     |    1     |        0   |        0   |       0    |       1     |
| COND       | en->cs_so         |  50 |    1     |    1     |        0   |        0   |       0    |       1     |
| COND       | cs_id->cs_id_norm |  50 |    1     |    0.96  |       -4   |      -10   |       0    |       0.5   |
| COND       | cs_so->cs_so_norm |  50 |    1     |    1     |        0   |        0   |       0    |       1     |
| NUM        | en->cs_id         |  50 |    1     |    0.96  |       -4   |      -10   |       0    |       0.5   |
| NUM        | en->cs_so         |  50 |    1     |    0.98  |       -2   |       -6   |       0    |       1     |
| NUM        | cs_id->cs_id_norm |  50 |    0.96  |    0.98  |        2   |        0   |       6    |       1     |
| NUM        | cs_so->cs_so_norm |  50 |    0.98  |    0.98  |        0   |        0   |       0    |       1     |
| PLAIN      | en->cs_id         |  50 |    1     |    0.98  |       -2   |       -6   |       0    |       1     |
| PLAIN      | en->cs_so         |  50 |    1     |    1     |        0   |        0   |       0    |       1     |
| PLAIN      | cs_id->cs_id_norm |  50 |    0.98  |    1     |        2   |        0   |       6    |       1     |
| PLAIN      | cs_so->cs_so_norm |  50 |    1     |    1     |        0   |        0   |       0    |       1     |

## Per-model change vs reference (Holm-corrected p)

| model                        | comparison        |   delta_pp |   ci_lo_pp |   ci_hi_pp |   p_mcnemar |   p_holm |
|:-----------------------------|:------------------|-----------:|-----------:|-----------:|------------:|---------:|
| compat:gemini-3.5-flash-lite | en->cs_id         |         -3 |         -7 |          0 |       0.25  |        1 |
| compat:gemini-3.5-flash-lite | en->cs_so         |         -1 |         -3 |          0 |       1     |        1 |
| compat:gemini-3.5-flash-lite | cs_id->cs_id_norm |          2 |         -2 |          6 |       0.625 |        1 |
| compat:gemini-3.5-flash-lite | cs_so->cs_so_norm |          2 |          0 |          5 |       0.5   |        1 |
| compat:gemma-4-26b-a4b-it    | en->cs_id         |         -1 |         -3 |          0 |       1     |        1 |
| compat:gemma-4-26b-a4b-it    | en->cs_so         |          0 |         -3 |          3 |       1     |        1 |
| compat:gemma-4-26b-a4b-it    | cs_id->cs_id_norm |         -1 |         -3 |          0 |       1     |        1 |
| compat:gemma-4-26b-a4b-it    | cs_so->cs_so_norm |         -1 |         -3 |          0 |       1     |        1 |

## Error taxonomy (share of generations)

| variant    |   logic_error |   no_code |   pass |   requirement_violation |
|:-----------|--------------:|----------:|-------:|------------------------:|
| cs_id      |         0.01  |     0.005 |  0.97  |                   0.015 |
| cs_id_norm |         0.015 |     0.005 |  0.975 |                   0.005 |
| cs_so      |         0.005 |     0.005 |  0.985 |                   0.005 |
| cs_so_norm |         0     |     0.01  |  0.99  |                   0     |
| en         |         0.005 |     0.005 |  0.99  |                   0     |

## Normalise-to-English recovery

| model                        | lang   |   en |    cs |   cs_norm |   drop_pp |   recovered_pp |   recovery_frac |
|:-----------------------------|:-------|-----:|------:|----------:|----------:|---------------:|----------------:|
| compat:gemini-3.5-flash-lite | id     | 0.99 | 0.96  |     0.98  |       3   |            2   |           0.667 |
| compat:gemini-3.5-flash-lite | so     | 0.99 | 0.98  |     1     |       1   |            2   |           2     |
| compat:gemma-4-26b-a4b-it    | id     | 0.99 | 0.98  |     0.97  |       1   |           -1   |          -1     |
| compat:gemma-4-26b-a4b-it    | so     | 0.99 | 0.99  |     0.98  |       0   |           -1   |         nan     |
| ALL                          | id     | 0.99 | 0.97  |     0.975 |       2   |            0.5 |           0.25  |
| ALL                          | so     | 0.99 | 0.985 |     0.99  |       0.5 |            0.5 |           1     |

## Pipeline

```json
{
 "jobs_done": 1000,
 "dead_letters": 0,
 "mean_llm_ms": 20511.159220695496,
 "mean_total_ms": 20534.987972021103,
 "tokens_in": 121202,
 "tokens_out": 54450,
 "counters": {
  "retries": 2526,
  "dead_letters": 281,
  "lease_expirations": 1
 }
}
```