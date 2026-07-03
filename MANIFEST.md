# Archive Manifest

Files in this archive, sized as of submission to *Cryptologia* (June 2026).

## Code

- `structenc_hc.py` — load-bearing permutation-corrected hand-cranking residual
  probe, plus the §3.9 2D templating/non-stationarity decomposition, the §3.12
  sliding-window topology detector, and the §3.11 synthetic-control generators.
  Standard library only. Run `python structenc_hc.py --demo` for the
  self-contained validation battery.
- `normalize-tokenization.py` — byte-grain + LZ76 normalisation

## Manuscript

- `paper-b-cryptologia-submission-draft.pdf` — manuscript with author details
- `paper-b-cryptologia-anonymous.pdf` — manuscript with author details redacted (anonymous peer review)

## Data

Per-corpus token streams and per-corpus permutation-correction outputs will be
added in v1.1 alongside the camera-ready manuscript. The corpora themselves are
listed in DATA-AVAILABILITY.md with their public sources.

## Documentation

- `README.md` — top-level orientation, citation, and reproduction notes
- `DATA-AVAILABILITY.md` — formal data-availability statement
- `SYNTHETIC-VALIDATION.md` — self-contained `--demo` validation battery
- `LICENSE` — MIT license for code
- `MANIFEST.md` — this file
