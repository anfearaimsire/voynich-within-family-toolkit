# Data Availability Statement

All code and corpora used in this study are deposited in this repository and
archived with persistent DOIs through Zenodo on each tagged release.

**Code:**
- `structenc_hc.py` — permutation-baseline-corrected hand-cranking residual
  probe (the primary instrument).
- `normalize-tokenization.py` — byte-grain and Lempel-Ziv normalisation for
  cross-system comparison.
- `pipeline/parse_q20.py` — Voynichese Currier-B section 20 parser.

**Corpora:**
- Voynichese q20 parsed token stream — derived from the publicly available
  YaleDHLab Voynich token-coordinate database.
- Eight Latin litanies (Saints, Loreto, Holy Name, Sacred Heart, Most Precious
  Blood, Saint Joseph, Saint Michael) plus the romanised Koine Greek Akathist
  Hymn to the Theotokos — public-domain compilations from preces-latinae.org,
  EWTN, catholicculture.org.
- Tocharian A formulaic Maitreya excerpt — University of Texas Early Indo-European
  Online (EIEOL) plus TITUS database (THT 888 passages 29–32).
- Reconstructed Babington-style nomenclator cipher (1,513 symbol tokens, 57
  distinct symbols, encoding a condensed Mary Stuart Gallows Letter plaintext).
  Reconstruction is original to this work and is provided here in its entirety.
- GPT-2 large base output (762M, top-k=40, no prompt conditioning, 14,987 tokens)
  drawn from the HuggingFace `spacerini/gpt2-outputs` dataset.

**Reproducibility:** The full battery reported in the paper can be regenerated
from a clean checkout by running:

```
python structenc_hc.py --battery all --n_perm 1000
```

Per-corpus outputs are written to `reports/`. No external API calls or
proprietary tools are required.

**No human-subjects or animal-subjects data** were collected in this study;
ethical approval is therefore not applicable.

**Conflicts of interest:** the author declares none.
