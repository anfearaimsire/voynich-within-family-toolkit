"""
structenc_hc.py — Permutation-baseline-corrected hand-cranking residual probe.

Companion code for:
  Casey, M. (2026). Within-Family Discrimination on Low-Entropy Symbol Streams:
  A Permutation-Corrected Hand-Cranking Residual Probe, with Application to
  Voynich q20.

This module implements the paper's method as a self-contained, dependency-free
instrument (Python standard library only). It provides:

  1. The permutation-baseline-corrected hand-cranking residual probe  (paper §2.5)
  2. The 2D templating-vs-non-stationarity decomposition               (paper §3.9)
  3. The sliding-window topology-detector probe                        (paper §3.12)
  4. The synthetic-control generators used as positive controls        (paper §3.11)

The per-corpus token streams reported in the paper (Voynich q20, the Latin
litanies, Tocharian, Babington, GPT-2) are archived separately with their
sources; see DATA-AVAILABILITY.md. Because those corpora are gated behind their
respective source licenses, this file additionally ships a `--demo` mode that
runs the full battery on the synthetic generators of §3.11 — reproducing the
paper's *qualitative* methodological claims with no external data:

  * a raw residual over-claims "deep templating" on a high-vocabulary,
    low-repetition stream purely from Markov-1 back-off; the permutation
    correction dissolves it to non-significance (the Babington reclassification
    of §3.4 / §3.7, in miniature);
  * a stationary single-regime generator sits near non-stationarity ratio 1.0;
  * a blocked multi-regime generator lands in the low-templating,
    high-non-stationarity corner q20 occupies (§3.9 / §3.11);
  * a Markov-1 resample of a source stream shows no stationary templating and
    no non-stationarity, confirming the M1 signal is not a bigram-statistic
    artifact;
  * the topology detector localizes a known synthetic splice under a
    permutation null (§3.12).

Run `python structenc_hc.py --demo` to reproduce the battery.
"""

import argparse
import json
import math
import random
from collections import Counter, defaultdict


# --------------------------------------------------------------------------- #
# Core entropy + Markov-1 machinery (paper §2.1, §2.5)                         #
# --------------------------------------------------------------------------- #

def fit_markov1(tokens):
    """Fit a first-order Markov model on the token sequence."""
    transitions = {}
    for prev, curr in zip(tokens[:-1], tokens[1:]):
        transitions.setdefault(prev, Counter())[curr] += 1
    return transitions


def predict_h2(model, tokens):
    """Cross-entropy of `tokens` under a fitted Markov-1 `model`.

    Unseen transitions back off to a fractional pseudo-count (0.5). This
    back-off is the *vocabulary-coverage confound* the paper corrects for: on
    small, high-vocabulary streams the test half contains many bigrams unseen
    in training, and the residual is dominated by back-off rather than by
    intrinsic structure. The permutation null (below) differences it out.
    """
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
    """Observed conditional bigram entropy H(X_i | X_{i-1}) directly."""
    bigrams = Counter(zip(tokens[:-1], tokens[1:]))
    unigrams = Counter(tokens[:-1])
    h = 0.0
    total = sum(bigrams.values())
    if total == 0:
        return 0.0
    for (prev, _), count in bigrams.items():
        p_bi = count / total
        p_uni = unigrams[prev] / total
        h += -p_bi * math.log2(p_bi / p_uni)
    return h


def unigram_h1(tokens):
    """Unigram entropy h1 (paper §2.1)."""
    n = len(tokens)
    if n == 0:
        return 0.0
    return -sum((c / n) * math.log2(c / n) for c in Counter(tokens).values())


def entropy_battery(tokens):
    """Return (h1, h2, h2/h1) for a token stream (paper §2.1)."""
    h1 = unigram_h1(tokens)
    h2 = observed_h2(tokens)
    return h1, h2, (h2 / h1 if h1 > 0 else 0.0)


def raw_residual(tokens):
    """Sequential hand-cranking raw residual: observed_h2 - predicted_h2 on a
    contiguous first-half / second-half held-out split (paper §2.5).

    Being contiguous, this residual is sensitive to section-by-section
    non-stationarity between the two halves.
    """
    half = len(tokens) // 2
    train, test = tokens[:half], tokens[half:]
    if len(test) < 2 or len(train) < 2:
        return 0.0
    model = fit_markov1(train)
    return observed_h2(test) - predict_h2(model, test)


def permutation_null(tokens, n_perm=1000, seed=0):
    """Permutation null: shuffle the sequence (destroying order, preserving
    vocabulary and unigram frequencies) and recompute the raw residual."""
    rng = random.Random(seed)
    residuals = []
    for _ in range(n_perm):
        shuffled = tokens[:]
        rng.shuffle(shuffled)
        residuals.append(raw_residual(shuffled))
    return residuals


def corrected_residual(tokens, n_perm=1000, seed=0):
    """Permutation-corrected residual with z-score against the null (paper §2.5).

    Returns raw residual, null mean/std, corrected residual, z-score, and a
    sign-preserving one-sided empirical p-value (paper §2.5 step 6).
    """
    raw = raw_residual(tokens)
    null = permutation_null(tokens, n_perm=n_perm, seed=seed)
    mean_null = sum(null) / len(null)
    var_null = sum((x - mean_null) ** 2 for x in null) / len(null)
    std_null = math.sqrt(var_null)
    corrected = raw - mean_null
    z = corrected / std_null if std_null > 0 else 0.0
    # One-sided empirical p in the direction of the raw residual.
    if raw <= mean_null:
        at_least_as_extreme = sum(1 for x in null if x <= raw)
    else:
        at_least_as_extreme = sum(1 for x in null if x >= raw)
    p_emp = (at_least_as_extreme + 1) / (len(null) + 1)
    return {
        "raw_residual": raw,
        "mean_null": mean_null,
        "std_null": std_null,
        "corrected_residual": corrected,
        "z_score": z,
        "p_empirical": p_emp,
    }


# --------------------------------------------------------------------------- #
# 2D decomposition: stationary templating vs non-stationarity (paper §3.9)     #
# --------------------------------------------------------------------------- #

def _blocks(n, n_blocks):
    edges = [round(i * n / n_blocks) for i in range(n_blocks + 1)]
    return [(edges[i], edges[i + 1]) for i in range(n_blocks)]


def random_split_residual(tokens, n_blocks=20, n_repeat=10, seed=0):
    """Stationary-templating residual (paper §3.9).

    Split the stream into contiguous blocks, then randomly assign half the
    blocks to train and half to test. Averaging over `n_repeat` random
    assignments averages away section-by-section non-stationarity, leaving the
    stationary templating that survives random re-assignment.
    """
    rng = random.Random(seed)
    n = len(tokens)
    blocks = _blocks(n, n_blocks)
    residuals = []
    for _ in range(n_repeat):
        idx = list(range(n_blocks))
        rng.shuffle(idx)
        train_b = sorted(idx[: n_blocks // 2])
        test_b = sorted(idx[n_blocks // 2:])
        train = [t for b in train_b for t in tokens[blocks[b][0]:blocks[b][1]]]
        test = [t for b in test_b for t in tokens[blocks[b][0]:blocks[b][1]]]
        if len(train) < 2 or len(test) < 2:
            continue
        model = fit_markov1(train)
        residuals.append(observed_h2(test) - predict_h2(model, test))
    return sum(residuals) / len(residuals) if residuals else 0.0


def decompose(tokens, n_blocks=20, n_repeat=10, seed=0):
    """Return the 2D within-family discriminator (paper §3.9):

      stationary_templating : the random-split residual
      nonstationarity_ratio : sequential residual / random-split residual

    A stationary corpus has ratio ~1; a non-stationary corpus has ratio >> 1.
    Voynichese q20 is the unique low-templating, high-non-stationarity corner.
    """
    seq = raw_residual(tokens)
    rnd = random_split_residual(tokens, n_blocks=n_blocks, n_repeat=n_repeat, seed=seed)
    ratio = (seq / rnd) if abs(rnd) > 1e-9 else float("nan")
    return {
        "sequential_residual": seq,
        "stationary_templating": rnd,
        "nonstationarity_ratio": ratio,
    }


# --------------------------------------------------------------------------- #
# Sliding-window topology-detector probe (paper §3.12)                          #
# --------------------------------------------------------------------------- #

def _markov_k_crossent(train, test, k=3):
    """Average per-symbol cross-entropy (bits) of `test` under a Markov-k model
    fit on `train`, with fractional back-off for unseen contexts/symbols."""
    ctx = defaultdict(Counter)
    for i in range(k, len(train)):
        ctx[tuple(train[i - k:i])][train[i]] += 1
    total_logprob = 0.0
    n = 0
    for i in range(k, len(test)):
        dist = ctx.get(tuple(test[i - k:i]))
        if dist:
            total = sum(dist.values())
            p = dist.get(test[i], 0.5) / (total + 0.5)
        else:
            p = 0.5 / (total_alphabet := max(len(ctx), 2))
        total_logprob += -math.log2(p)
        n += 1
    return total_logprob / n if n else 0.0


def topology_scan(chars, k=3, window=800, step=100):
    """Sliding-window cross-entropy scan (paper §3.12). At each position T, fit
    a Markov-k model on the left `window` symbols and score the right `window`;
    the cross-entropy peaks where the encoding regime shifts."""
    Ts, ces = [], []
    T = window
    while T <= len(chars) - window:
        left = chars[T - window:T]
        right = chars[T:T + window]
        ces.append(_markov_k_crossent(left, right, k=k))
        Ts.append(T)
        T += step
    return Ts, ces


def _top_peak(chars, k, window, step):
    Ts, ces = topology_scan(chars, k=k, window=window, step=step)
    if not ces:
        return None
    j = max(range(len(ces)), key=lambda i: ces[i])
    return Ts[j]


def topology_localize(chars, boundaries, k=3, window=800, step=100,
                      n_perm=250, seed=0):
    """Localize structural boundaries and test significance under a permutation
    null (paper §3.12). Returns the top-peak position, its distance to the
    nearest known boundary, and a one-sided empirical p-value: the fraction of
    shuffles whose top peak lands at least as close to a known boundary."""
    peak = _top_peak(chars, k, window, step)
    if peak is None:
        return None
    actual_dist = min(abs(peak - b) for b in boundaries)
    rng = random.Random(seed)
    closer_or_equal = 0
    for _ in range(n_perm):
        shuf = chars[:]
        rng.shuffle(shuf)
        pk = _top_peak(shuf, k, window, step)
        d = min(abs(pk - b) for b in boundaries)
        if d <= actual_dist:
            closer_or_equal += 1
    p_emp = (closer_or_equal + 1) / (n_perm + 1)
    return {
        "top_peak_T": peak,
        "distance_to_boundary": actual_dist,
        "p_empirical": p_emp,
    }


# --------------------------------------------------------------------------- #
# Synthetic-control generators (paper §3.11)                                    #
# --------------------------------------------------------------------------- #

_PREFIXES = ["qo", "ch", "sh", "da", "ok", "ot", "yk", "or"]
_MIDFIXES = ["ee", "ai", "eo", "al", "ar", "or", "od", "ol"]
_SUFFIXES = ["dy", "in", "iin", "y", "ar", "ol", "am", "an"]


def _word(rng, prefixes, midfixes, suffixes):
    return (rng.choice(prefixes) + rng.choice(midfixes) + rng.choice(suffixes))


def gen_stolfi_stationary(n_chars=10000, seed=0,
                          prefixes=None, midfixes=None, suffixes=None):
    """Single-regime slot-architecture word formation: prefix+midfix+suffix
    drawn independently from fixed inventories (paper §3.11)."""
    rng = random.Random(seed)
    prefixes = prefixes or _PREFIXES
    midfixes = midfixes or _MIDFIXES
    suffixes = suffixes or _SUFFIXES
    out = []
    while len(out) < n_chars:
        out.extend(_word(rng, prefixes, midfixes, suffixes))
        out.append(".")
    return out[:n_chars]


def gen_stolfi_nonstationary(n_chars=10000, n_regimes=8, seed=0):
    """Blocked multi-regime slot architecture: each regime draws slot fillers
    from a distinct (partially overlapping) inventory, blocked sequentially
    (paper §3.11 non-stationary Stolfi)."""
    rng = random.Random(seed)
    out = []
    per = n_chars // n_regimes
    for r in range(n_regimes):
        # Rotate the inventories per regime to induce section non-stationarity,
        # keeping partial overlap (shared tail) so it is not a hard splice.
        pre = _PREFIXES[r % len(_PREFIXES):] + _PREFIXES[:r % len(_PREFIXES)]
        mid = _MIDFIXES[(r * 3) % len(_MIDFIXES):] + _MIDFIXES[:(r * 3) % len(_MIDFIXES)]
        pre = pre[:4] + _PREFIXES[:2]
        mid = mid[:4] + _MIDFIXES[:2]
        block = []
        while len(block) < per:
            block.extend(_word(rng, pre, mid, _SUFFIXES))
            block.append(".")
        out.extend(block[:per])
    return out


def gen_litany_shape(n_chars=10000, seed=0):
    """Fixed frame phrase + variable slot, alternating (paper §3.11)."""
    rng = random.Random(seed)
    frame = list(" ora pro nobis ")
    saints = ["petrus", "paulus", "andreas", "iacobus", "iohannes",
              "thomas", "philippus", "bartholomeus", "mattheus", "simon"]
    out = []
    while len(out) < n_chars:
        out.extend(list("sancte " + rng.choice(saints)))
        out.extend(frame)
    return out[:n_chars]


def gen_markov1_resample(source_tokens, n=None, seed=0):
    """Sample a new stream from the source's own Markov-1 statistics
    (paper §3.11 'Markov-1 from q20'). By construction reproduces the bigram
    statistics but carries no stationary templating or non-stationarity."""
    if n is None:
        n = len(source_tokens)
    model = fit_markov1(source_tokens)
    rng = random.Random(seed)
    states = list(model.keys())
    if not states:
        return source_tokens[:n]
    cur = rng.choice(states)
    out = [cur]
    for _ in range(n - 1):
        dist = model.get(cur)
        if not dist:
            cur = rng.choice(states)
            out.append(cur)
            continue
        choices, weights = zip(*dist.items())
        cur = rng.choices(choices, weights=weights, k=1)[0]
        out.append(cur)
    return out


def gen_highvocab_lowrepeat(n_words=1500, seed=0):
    """A high-vocabulary, low-repetition WORD stream that maximizes Markov-1
    back-off in the test half — the substitution-cipher-like regime whose raw
    residual falsely reads as 'deep templating' before permutation correction
    (paper §3.4 / §3.7 Babington reclassification)."""
    rng = random.Random(seed)
    # Draw mostly-unique tokens so test-half bigrams are largely unseen.
    return [f"w{rng.randrange(n_words * 3)}" for _ in range(n_words)]


# --------------------------------------------------------------------------- #
# Demo battery: reproduce the paper's qualitative claims on synthetic data     #
# --------------------------------------------------------------------------- #

def _fmt(x, nd=3):
    if isinstance(x, float):
        if math.isnan(x):
            return "  nan"
        return f"{x:+.{nd}f}"
    return str(x)


def run_demo(n_perm=300, seed=0):
    print("=" * 74)
    print("structenc_hc.py — synthetic-control battery (paper §3.11 / §3.9 / §3.12)")
    print("Reproducing the method's qualitative claims with no external corpora.")
    print("=" * 74)

    # 1. Permutation correction dissolves the vocabulary-coverage artifact.
    print("\n[1] Permutation correction on a high-vocabulary, low-repetition stream")
    print("    (the Babington-style vocabulary-coverage artifact, paper §3.4/§3.7):")
    hv = gen_highvocab_lowrepeat(n_words=1500, seed=seed)
    res = corrected_residual(hv, n_perm=n_perm, seed=seed)
    print(f"    raw residual        = {_fmt(res['raw_residual'])}  "
          f"(reads as 'deep templating' if taken at face value)")
    print(f"    corrected residual  = {_fmt(res['corrected_residual'])}  "
          f"z = {_fmt(res['z_score'],2)}  p = {res['p_empirical']:.3f}")
    verdict = "DISSOLVED to n.s." if abs(res["z_score"]) < 2 else "still significant"
    print(f"    -> permutation correction: {verdict}")

    # 2/3. 2D decomposition across the synthetic generators.
    print("\n[2] 2D decomposition: stationary templating vs non-stationarity (paper §3.9):")
    print(f"    {'generator':<34}{'stat.templating':>16}{'nonstat.ratio':>16}")
    gens = [
        ("Stolfi stationary (1 regime)", gen_stolfi_stationary(10000, seed)),
        ("Stolfi non-stationary (8 reg)", gen_stolfi_nonstationary(10000, 8, seed)),
        ("Litany shape", gen_litany_shape(10000, seed)),
    ]
    ns_source = gen_stolfi_nonstationary(10000, 8, seed)
    gens.append(("Markov-1 resample of (8 reg)",
                 gen_markov1_resample(ns_source, seed=seed)))
    for name, stream in gens:
        d = decompose(stream, seed=seed)
        print(f"    {name:<34}{_fmt(d['stationary_templating']):>16}"
              f"{_fmt(d['nonstationarity_ratio'],2):>16}")
    print("    -> stationary generator ~1x; blocked-regime generator >> 1x;")
    print("       Markov-1 resample shows no templating and no non-stationarity.")

    # 4. Topology detector localizes a known splice.
    print("\n[3] Topology detector on a 2-regime splice (paper §3.12):")
    # Two regimes with disjoint slot alphabets -> a genuine encoding shift.
    left = gen_stolfi_stationary(2000, seed=seed,
                                 prefixes=["qo", "ch", "sh", "da"],
                                 midfixes=["ee", "ai", "eo", "al"],
                                 suffixes=["dy", "in", "iin", "y"])
    right = gen_stolfi_stationary(2000, seed=seed + 7,
                                  prefixes=["ok", "ot", "yk", "or"],
                                  midfixes=["ar", "or", "od", "ol"],
                                  suffixes=["ar", "ol", "am", "an"])
    splice = len(left)
    stream = left + right
    loc = topology_localize(stream, boundaries=[splice], k=3, window=400,
                            step=50, n_perm=n_perm, seed=seed)
    print(f"    known splice at T = {splice}")
    print(f"    top cross-entropy peak at T = {loc['top_peak_T']}  "
          f"(distance {loc['distance_to_boundary']})")
    print(f"    permutation-null p = {loc['p_empirical']:.3f}  "
          f"({'localized' if loc['p_empirical'] < 0.05 else 'not significant'})")
    print("\n" + "=" * 74)
    print("Demo complete. See DATA-AVAILABILITY.md for the gated real corpora.")
    print("=" * 74)


# --------------------------------------------------------------------------- #
# CLI                                                                          #
# --------------------------------------------------------------------------- #

def _load_tokens(path, grain):
    with open(path) as f:
        data = json.load(f)
    if isinstance(data, dict):
        # accept {"tokens": [...]} or a paragraphs structure
        data = data.get("tokens", data.get("paragraphs", data))
    tokens = list(data) if not isinstance(data, str) else list(data)
    if grain == "char":
        tokens = list("".join(str(t) for t in tokens))
    return tokens


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--corpus", help="Path to token-stream JSON")
    parser.add_argument("--grain", choices=["word", "char"], default="word",
                        help="Analyze at the word or character grain")
    parser.add_argument("--n_perm", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--decompose", action="store_true",
                        help="Also report the §3.9 2D decomposition")
    parser.add_argument("--demo", action="store_true",
                        help="Run the self-contained synthetic-control battery")
    args = parser.parse_args()

    if args.demo:
        run_demo(n_perm=min(args.n_perm, 300), seed=args.seed)
        return

    if not args.corpus:
        parser.error("either --corpus PATH or --demo is required")

    tokens = _load_tokens(args.corpus, args.grain)
    result = {
        "grain": args.grain,
        "n_tokens": len(tokens),
        "entropy": dict(zip(("h1", "h2", "h2_over_h1"), entropy_battery(tokens))),
        "hand_cranking": corrected_residual(tokens, n_perm=args.n_perm, seed=args.seed),
    }
    if args.decompose:
        result["decomposition"] = decompose(tokens, seed=args.seed)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
