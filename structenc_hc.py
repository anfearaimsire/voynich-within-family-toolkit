"""
structenc_hc.py — Permutation-baseline-corrected hand-cranking residual probe.

Companion code for:
  Casey, M. (2026). Within-Family Discrimination on Low-Entropy Symbol Streams.
  Submitted to Cryptologia.

The full working version of this script (multi-grain support, byte-level
normalization, all per-corpus harnesses) will be added in v1.1 alongside the
camera-ready manuscript. The skeleton below documents the algorithm interface
for reviewer reference.
"""

import argparse
import json
import math
import random
from collections import Counter


def fit_markov1(tokens):
    """Fit a first-order Markov model on the token sequence."""
    transitions = {}
    for prev, curr in zip(tokens[:-1], tokens[1:]):
        transitions.setdefault(prev, Counter())[curr] += 1
    return transitions


def predict_h2(model, tokens):
    """Predict conditional bigram entropy under the fitted Markov-1 model."""
    total_logprob = 0.0
    n = 0
    for prev, curr in zip(tokens[:-1], tokens[1:]):
        next_dist = model.get(prev)
        if not next_dist:
            continue
        total = sum(next_dist.values())
        p = next_dist.get(curr, 0.5) / total
        total_logprob += -math.log2(p)
        n += 1
    return total_logprob / n if n else 0.0


def observed_h2(tokens):
    """Compute observed conditional bigram entropy directly."""
    bigrams = Counter(zip(tokens[:-1], tokens[1:]))
    unigrams = Counter(tokens[:-1])
    h = 0.0
    total = sum(bigrams.values())
    for (prev, _), count in bigrams.items():
        p_bi = count / total
        p_uni = unigrams[prev] / total
        h += -p_bi * math.log2(p_bi / p_uni)
    return h


def raw_residual(tokens):
    """Hand-cranking raw residual: observed_h2 - predicted_h2 on a held-out split."""
    half = len(tokens) // 2
    train, test = tokens[:half], tokens[half:]
    model = fit_markov1(train)
    return observed_h2(test) - predict_h2(model, test)


def permutation_null(tokens, n_perm=1000, seed=0):
    """Build a permutation null by shuffling the token sequence."""
    rng = random.Random(seed)
    residuals = []
    for _ in range(n_perm):
        shuffled = tokens[:]
        rng.shuffle(shuffled)
        residuals.append(raw_residual(shuffled))
    return residuals


def corrected_residual(tokens, n_perm=1000):
    """Permutation-corrected residual with z-score against the null."""
    raw = raw_residual(tokens)
    null = permutation_null(tokens, n_perm=n_perm)
    mean_null = sum(null) / len(null)
    var_null = sum((x - mean_null) ** 2 for x in null) / len(null)
    std_null = math.sqrt(var_null)
    corrected = raw - mean_null
    z = corrected / std_null if std_null > 0 else 0.0
    return {
        "raw_residual": raw,
        "mean_null": mean_null,
        "std_null": std_null,
        "corrected_residual": corrected,
        "z_score": z,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", required=True, help="Path to token-stream JSON")
    parser.add_argument("--n_perm", type=int, default=1000)
    args = parser.parse_args()
    with open(args.corpus) as f:
        tokens = json.load(f)
    result = corrected_residual(tokens, n_perm=args.n_perm)
    print(json.dumps(result, indent=2))
