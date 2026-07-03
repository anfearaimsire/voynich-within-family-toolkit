# Voynich Within-Family Discrimination Toolkit

Companion code and data archive for the manuscript:

**Within-Family Discrimination on Low-Entropy Symbol Streams: A Permutation-Corrected Hand-Cranking Residual Probe, with Application to Voynich q20**

Michael Casey · Independent researcher · anfearaimsire@gmail.com

Submitted to *Cryptologia*, June 2026.

---

## What's in this archive

| File | What it is |
|---|---|
| `paper-b-cryptologia-submission-draft.pdf` | The manuscript (with author details) |
| `paper-b-cryptologia-anonymous.pdf` | The manuscript with author details redacted (anonymous review) |
| `structenc_hc.py` | The corrected hand-cranking residual probe + 2D decomposition (§3.9) + topology detector (§3.12) + synthetic controls (§3.11) |
| `normalize-tokenization.py` | Byte-grain and Lempel-Ziv normalisation for cross-system comparison |
| `SYNTHETIC-VALIDATION.md` | Self-contained `--demo` battery reproducing the method's claims with no external data |
| `pipeline/parse_q20.py` | Parser for the Voynich Currier-B section 20 (EVA transliteration) |
| `data/q20_paragraphs.json` | Voynichese q20 parsed token stream (1,870 word tokens, 9,965 chars) |
| `data/latin_litany/` | Eight Latin litanies (~3,961 word tokens), plus the Akathist Hymn in romanised Koine Greek |
| `data/tocharian_maitreya.txt` | Tocharian A Maitreya formulaic excerpt (285 word tokens / 1,252 chars) |
| `data/babington_cipher.txt` | Reconstructed Babington-style nomenclator cipher (1,513 symbol tokens) |
| `data/gpt2_large_baseline.txt` | GPT-2 large base output (762M, top-k=40), 14,987 tokens |
| `reports/` | Per-corpus permutation-correction outputs |

---

## How to reproduce

1. Python 3.11+ recommended. **No dependencies** — standard library only, no
   external API calls.
2. Reproduce the method's claims with **no external data** (self-contained
   synthetic-control battery — see `SYNTHETIC-VALIDATION.md`):
   ```
   python structenc_hc.py --demo
   ```
3. Run the probe on a corpus token stream (JSON list of tokens), at either
   grain, optionally with the §3.9 2D decomposition:
   ```
   python structenc_hc.py --corpus data/q20_paragraphs.json --grain char --n_perm 1000 --decompose
   ```

The `data/` corpora and the `pipeline/parse_q20.py` parser are gated behind
their source licenses and are archived separately; see `DATA-AVAILABILITY.md`.

---

## How to cite

```bibtex
@article{casey_voynich_2026,
  title   = {Within-Family Discrimination on Low-Entropy Symbol Streams:
             A Permutation-Corrected Hand-Cranking Residual Probe,
             with Application to Voynich q20},
  author  = {Casey, Michael},
  journal = {Cryptologia},
  year    = {2026},
  note    = {Submitted},
  doi     = {[Zenodo DOI for code/data: minted on release]},
  url     = {https://github.com/anfearaimsire/voynich-within-family-toolkit}
}
```

---

## Source attribution for the included corpora

- **Voynich q20**: parsed from the YaleDHLab Voynich token-coordinate database.
  https://collections.library.yale.edu/catalog/2002046
- **Latin litanies**: public-domain texts compiled from preces-latinae.org, EWTN,
  and catholicculture.org.
- **Tocharian Maitreya excerpt**: University of Texas Early Indo-European Online
  (EIEOL) lessons + the TITUS database (THT 888 passages 29–32).
- **Babington reconstruction**: condensed Mary Stuart "Gallows Letter" (July 17 1586)
  enciphered with 23 homophonic letter substitutions, 36 whole-word nomenclator
  entries, 4 nulls, 1 doubler. Reconstruction by the author.
- **GPT-2 large baseline**: HuggingFace `spacerini/gpt2-outputs` dataset, base
  sampling at top-k=40, no prompt conditioning.

---

## License

Code: MIT (see `LICENSE`). Data: CC-BY 4.0 where the underlying source allows
(Voynich and Tocharian parsed streams are derivative of public-domain sources;
the Babington reconstruction is original). Per-corpus data sources and terms are
listed in `DATA-AVAILABILITY.md`.

---

## Status

This archive accompanies a peer-review submission to *Cryptologia*. Versioned via
GitHub releases, with DOIs minted by Zenodo on each tagged release. Issues, bug
reports, and extension proposals welcome via GitHub Issues.
