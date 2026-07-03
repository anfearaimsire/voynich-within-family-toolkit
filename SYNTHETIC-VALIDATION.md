# Synthetic-Control Validation (self-contained)

The per-corpus token streams reported in the paper (Voynich q20, the eight Latin
litanies, Tocharian A, the Babington reconstruction, GPT-2 base) are archived
separately under their source licenses — see `DATA-AVAILABILITY.md`. Because
those corpora are gated, this repository ships a **self-contained validation
battery** that reproduces the paper's *methodological* claims on synthetic
generators that manufacture their own data, with **no external corpora, no
network access, and the Python standard library only**.

```
python structenc_hc.py --demo
```

The generators are the §3.11 synthetic positive-controls: single-regime
slot-architecture ("Stolfi stationary"), blocked multi-regime slot-architecture
("Stolfi non-stationary"), fixed-frame-plus-variable-slot ("Litany shape"), a
Markov-1 resample of a source stream, and a high-vocabulary / low-repetition
stream that maximizes Markov-1 back-off (the substitution-cipher-like regime).

## What the demo demonstrates

**1. Permutation correction dissolves the vocabulary-coverage artifact (§3.4 / §3.7).**
A high-vocabulary, low-repetition stream produces a large *raw* residual that,
taken at face value, reads as "deep templating." The permutation correction
removes it — this is the Babington reclassification (raw over-claim → n.s.) in
miniature:

```
raw residual        = -0.929   (reads as 'deep templating' if taken at face value)
corrected residual  = -0.023   z = -0.78   p = 0.246   -> DISSOLVED to n.s.
```

**2. The 2D decomposition separates templating from non-stationarity (§3.9).**
A stationary generator sits near non-stationarity ratio 1×; a blocked
multi-regime generator moves into the high-ratio corner; a Markov-1 resample
shows neither templating nor non-stationarity (confirming the M1 signal is not a
bigram-statistic artifact):

```
generator                          stat.templating    nonstat.ratio
Stolfi stationary (1 regime)                -0.014            +1.15
Stolfi non-stationary (8 reg)               -0.046            +4.93
Litany shape                                -0.012            +1.25
Markov-1 resample of (8 reg)                -0.017            +1.06
```

The 8-regime ratio (~4.9×) reproduces the paper's reported ~4.16× for its
8-regime blocked-Stolfi control (§3.11) to within estimator noise.

**3. The topology detector localizes a known splice (§3.12).**
Two regimes with disjoint slot alphabets are concatenated at a known position;
the sliding-window Markov-3 cross-entropy scan localizes the splice under a
permutation null:

```
known splice at T = 2000
top cross-entropy peak at T = 2000   (distance 0)
permutation-null p = 0.020   (localized)
```

## Scope of this validation

This battery validates that the **instrument behaves as specified** — the
permutation correction, the 2D decomposition, and the topology detector each do
what the paper says on data with known ground truth. It does **not** reproduce
the paper's Voynich q20 numbers, which require the gated q20 token stream; run
the same commands against that corpus (see `DATA-AVAILABILITY.md`) to reproduce
§3.8–§3.12. Exact synthetic values are seed-dependent (`--seed`, default 0) but
the qualitative pattern above is stable across seeds.
