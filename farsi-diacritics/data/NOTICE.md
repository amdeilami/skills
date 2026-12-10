# Data sources

- `homographs.tsv` — 285 Persian homographs and their pronunciations, derived from
  **HomoRich** (MahtaFetrat/HomoRich-G2P-Persian, CC0-1.0). Fetrat Qharabagh et al.,
  "Fast, Not Fancy: Rethinking G2P with Rich Data and Rule-Based Models", arXiv:2505.12973.
- The pronunciation dictionary is **not bundled**: `scripts/farsi_diacritics.py` downloads
  **KaamelDict** (MahtaFetrat/KaamelDict, ~116k words, GNU GPL) on first use into
  `~/.cache/farsi-diacritics/`. Its readings are suggestions; it contains colloquial and erroneous entries.
- Orthography rules follow the Persian Academy's *دستور خطّ فارسی* (فرهنگستان زبان و ادب فارسی,
  2nd edition, 1404/2025), https://apll.ir/
