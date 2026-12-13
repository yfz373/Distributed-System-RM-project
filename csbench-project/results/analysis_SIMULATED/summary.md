> **SIMULATED DATA** - at least one model is `mock:*`. The language effects below were *planted* in the simulator; this file validates the analysis code, not the research hypothesis.

# Analysis summary

## pass@1 (all tests of a task must pass)

| model       | variant    |   n |   pass_rate |   ci_lo |   ci_hi |   mean_test_frac |
|:------------|:-----------|----:|------------:|--------:|--------:|-----------------:|
| mock:medium | cs_id      | 100 |        0.83 |   0.745 |   0.891 |            0.87  |
| mock:medium | cs_id_norm | 100 |        0.88 |   0.802 |   0.93  |            0.908 |
| mock:medium | cs_so      | 100 |        0.77 |   0.678 |   0.842 |            0.828 |
| mock:medium | cs_so_norm | 100 |        0.87 |   0.79  |   0.922 |            0.903 |
| mock:medium | en         | 100 |        0.91 |   0.838 |   0.952 |            0.93  |
| mock:strong | cs_id      | 100 |        0.86 |   0.779 |   0.915 |            0.913 |
| mock:strong | cs_id_norm | 100 |        0.93 |   0.863 |   0.966 |            0.948 |
| mock:strong | cs_so      | 100 |        0.74 |   0.646 |   0.816 |            0.783 |
| mock:strong | cs_so_norm | 100 |        0.92 |   0.85  |   0.959 |            0.931 |
| mock:strong | en         | 100 |        0.96 |   0.902 |   0.984 |            0.971 |
| mock:weak   | cs_id      | 100 |        0.69 |   0.594 |   0.772 |            0.75  |
| mock:weak   | cs_id_norm | 100 |        0.77 |   0.678 |   0.842 |            0.845 |
| mock:weak   | cs_so      | 100 |        0.61 |   0.512 |   0.7   |            0.698 |
| mock:weak   | cs_so_norm | 100 |        0.74 |   0.646 |   0.816 |            0.822 |
| mock:weak   | en         | 100 |        0.78 |   0.689 |   0.85  |            0.86  |

## Change vs reference condition (pooled over models)

| category   | comparison        |   n |   rate_a |   rate_b |   delta_pp |   ci_lo_pp |   ci_hi_pp |   p_mcnemar |
|:-----------|:------------------|----:|---------:|---------:|-----------:|-----------:|-----------:|------------:|
| ALL        | en->cs_id         | 300 |    0.883 |    0.793 |     -9     |    -12.333 |     -6     |       0     |
| ALL        | en->cs_so         | 300 |    0.883 |    0.707 |    -17.667 |    -22     |    -13.667 |       0     |
| ALL        | cs_id->cs_id_norm | 300 |    0.793 |    0.86  |      6.667 |      4     |      9.667 |       0     |
| ALL        | cs_so->cs_so_norm | 300 |    0.707 |    0.843 |     13.667 |      9.667 |     17.667 |       0     |
| NEG        | en->cs_id         |  75 |    0.96  |    0.827 |    -13.333 |    -21.333 |     -6.667 |       0.002 |
| NEG        | en->cs_so         |  75 |    0.96  |    0.693 |    -26.667 |    -37.333 |    -17.333 |       0     |
| NEG        | cs_id->cs_id_norm |  75 |    0.827 |    0.92  |      9.333 |      4     |     16     |       0.016 |
| NEG        | cs_so->cs_so_norm |  75 |    0.693 |    0.92  |     22.667 |     13.333 |     32     |       0     |
| COND       | en->cs_id         |  75 |    0.84  |    0.76  |     -8     |    -14.667 |     -2.667 |       0.031 |
| COND       | en->cs_so         |  75 |    0.84  |    0.667 |    -17.333 |    -25.333 |     -9.333 |       0     |
| COND       | cs_id->cs_id_norm |  75 |    0.76  |    0.827 |      6.667 |      1.333 |     12.033 |       0.062 |
| COND       | cs_so->cs_so_norm |  75 |    0.667 |    0.773 |     10.667 |      4     |     17.333 |       0.008 |
| NUM        | en->cs_id         |  75 |    0.88  |    0.733 |    -14.667 |    -24     |     -6.667 |       0.001 |
| NUM        | en->cs_so         |  75 |    0.88  |    0.653 |    -22.667 |    -33.333 |    -13.333 |       0     |
| NUM        | cs_id->cs_id_norm |  75 |    0.733 |    0.84  |     10.667 |      4     |     18.667 |       0.008 |
| NUM        | cs_so->cs_so_norm |  75 |    0.653 |    0.827 |     17.333 |      9.333 |     26.667 |       0     |
| PLAIN      | en->cs_id         |  75 |    0.853 |    0.853 |      0     |      0     |      0     |       1     |
| PLAIN      | en->cs_so         |  75 |    0.853 |    0.813 |     -4     |     -9.333 |      0     |       0.25  |
| PLAIN      | cs_id->cs_id_norm |  75 |    0.853 |    0.853 |      0     |      0     |      0     |       1     |
| PLAIN      | cs_so->cs_so_norm |  75 |    0.813 |    0.853 |      4     |      0     |      9.333 |       0.25  |

## Per-model change vs reference (Holm-corrected p)

| model       | comparison        |   delta_pp |   ci_lo_pp |   ci_hi_pp |   p_mcnemar |   p_holm |
|:------------|:------------------|-----------:|-----------:|-----------:|------------:|---------:|
| mock:medium | en->cs_id         |         -8 |        -13 |         -3 |      0.0078 |   0.3984 |
| mock:medium | en->cs_so         |        -14 |        -21 |         -8 |      0.0001 |   0.007  |
| mock:medium | cs_id->cs_id_norm |          5 |          1 |         10 |      0.0625 |   1      |
| mock:medium | cs_so->cs_so_norm |         10 |          5 |         16 |      0.002  |   0.1074 |
| mock:strong | en->cs_id         |        -10 |        -16 |         -4 |      0.002  |   0.1074 |
| mock:strong | en->cs_so         |        -22 |        -30 |        -14 |      0      |   0      |
| mock:strong | cs_id->cs_id_norm |          7 |          3 |         12 |      0.0156 |   0.75   |
| mock:strong | cs_so->cs_so_norm |         18 |         11 |         26 |      0      |   0.0005 |
| mock:weak   | en->cs_id         |         -9 |        -15 |         -4 |      0.0039 |   0.2031 |
| mock:weak   | en->cs_so         |        -17 |        -25 |        -10 |      0      |   0.0009 |
| mock:weak   | cs_id->cs_id_norm |          8 |          3 |         14 |      0.0078 |   0.3984 |
| mock:weak   | cs_so->cs_so_norm |         13 |          7 |         20 |      0.0002 |   0.0137 |

## Error taxonomy (share of generations)

| variant    |   logic_error |   missing_function |   pass |   requirement_violation |   runtime_error |   syntax_error |
|:-----------|--------------:|-------------------:|-------:|------------------------:|----------------:|---------------:|
| cs_id      |         0.117 |              0.013 |  0.793 |                   0.04  |           0.013 |          0.023 |
| cs_id_norm |         0.097 |              0.003 |  0.86  |                   0.027 |           0.01  |          0.003 |
| cs_so      |         0.2   |              0.027 |  0.707 |                   0.03  |           0.02  |          0.017 |
| cs_so_norm |         0.09  |              0.007 |  0.843 |                   0.03  |           0.02  |          0.01  |
| en         |         0.067 |              0.007 |  0.883 |                   0.027 |           0.01  |          0.007 |

## Normalise-to-English recovery

| model       | lang   |    en |    cs |   cs_norm |   drop_pp |   recovered_pp |   recovery_frac |
|:------------|:-------|------:|------:|----------:|----------:|---------------:|----------------:|
| mock:medium | id     | 0.91  | 0.83  |     0.88  |     8     |          5     |           0.625 |
| mock:medium | so     | 0.91  | 0.77  |     0.87  |    14     |         10     |           0.714 |
| mock:strong | id     | 0.96  | 0.86  |     0.93  |    10     |          7     |           0.7   |
| mock:strong | so     | 0.96  | 0.74  |     0.92  |    22     |         18     |           0.818 |
| mock:weak   | id     | 0.78  | 0.69  |     0.77  |     9     |          8     |           0.889 |
| mock:weak   | so     | 0.78  | 0.61  |     0.74  |    17     |         13     |           0.765 |
| ALL         | id     | 0.883 | 0.793 |     0.86  |     9     |          6.667 |           0.741 |
| ALL         | so     | 0.883 | 0.707 |     0.843 |    17.667 |         13.667 |           0.774 |

## Pipeline

```json
{
 "jobs_done": 1500,
 "dead_letters": 0,
 "mean_llm_ms": 71.2622545560201,
 "mean_total_ms": 166.7192293802897,
 "tokens_in": 189650,
 "tokens_out": 52921,
 "counters": {}
}
```