"""
normalize-tokenization.py — byte-grain entropy + Lempel-Ziv 1976 normalised
complexity for cross-system corpus comparison.

Companion code for Casey 2026; see structenc_hc.py for the load-bearing
discrimination instrument.
"""

import argparse
import math
from collections import Counter


def byte_entropy(corpus_bytes, n=2):
    """Compute h_n / h_1 at the byte grain (UTF-8 stream)."""
    h1 = -sum(
        (c / len(corpus_bytes)) * math.log2(c / len(corpus_bytes))
        for c in Counter(corpus_bytes).values()
    )
    if n == 1:
        return h1, 1.0
    grams = Counter(
        tuple(corpus_bytes[i : i + n]) for i in range(len(corpus_bytes) - n + 1)
    )
    contexts = Counter(
        tuple(corpus_bytes[i : i + n - 1]) for i in range(len(corpus_bytes) - n + 1)
    )
    h_n = 0.0
    total = sum(grams.values())
    for gram, count in grams.items():
        p = count / total
        p_ctx = contexts[gram[:-1]] / total
        h_n += -p * math.log2(p / p_ctx)
    return h_n, h_n / h1


def lz76_complexity(symbols):
    """Lempel-Ziv 1976 c(n); return c(n) * log2(n) / n (normalised)."""
    seen = set()
    i = 0
    c = 0
    n = len(symbols)
    while i < n:
        j = i + 1
        while j <= n and tuple(symbols[i:j]) in seen:
            j += 1
        seen.add(tuple(symbols[i:j]))
        c += 1
        i = j
    return c * math.log2(n) / n if n > 1 else 0.0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    args = parser.parse_args()
    with open(args.input, "rb") as f:
        data = f.read()
    h2, ratio = byte_entropy(data, n=2)
    lz = lz76_complexity(data)
    print(f"byte-grain h2: {h2:.4f}")
    print(f"byte-grain h2/h1: {ratio:.4f}")
    print(f"LZ76 normalised complexity: {lz:.4f}")
