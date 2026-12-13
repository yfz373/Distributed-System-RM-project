# Native-speaker review checklist (do this BEFORE the real run)

The Indonesian (`idn`) and Somali (`so`) instructions in `csbench/tasks_data.py` were drafted by an AI assistant,
not by native speakers. Somali in particular may contain unnatural wording or terminology choices.

For each task, a reviewer should check:
1. Meaning is identical to the English sentence (same negation, condition, number, boundary such as "at least" vs "more than").
2. The sentence is natural code-switching a developer might actually write (English technical terms inside native syntax).
3. No ambiguity was introduced that does not exist in English.

Known weak spots to look at first: Somali for "even/odd", "divisible by", "except ... unless" (task T0xx leap year),
"exactly two equal sides", and the negative imperative forms ("ha tirtirin", "ha beddelin").
Fix wording in `tasks_data.py`, then run `make dataset test` (tests don't depend on wording).
Report inter-reviewer disagreement in the paper as a threat to validity.
