# Crossword Duo

A frictionless, accountless P2P cooperative and solo crossword web app hosted on GitHub Pages (`https://dhalik.github.io/crossword-duo/`).

## Features
- **Solo & P2P Co-op Play:** Play solo or share a 4-letter room code to solve together in real time over WebRTC (PeerJS).
- **Daily 5×5 Minis:** Automatically generated every morning at 05:00 UTC via GitHub Actions (`generator/daily_pipeline.py`) + Gemini (`gemini-flash-latest`).
- **Weekly 15×15 Standards:** Automatically generated every Sunday at 05:00 UTC (`generator/generate_standard_15x15.py`) using a CSP solver (MRV + forward checking) + Gemini theme/clue generation.
- **Editorial UI:** Clean minimalist design with solve timer, shareable results, and on-demand puzzle catalog (`puzzles/manifest.json`).

## Repository Structure
- `index.html`, `manifest.json`, `sw.js` — Single-file PWA frontend.
- `puzzles/` — On-demand puzzle catalog (`manifest.json`, `minis/`, `standard/`).
- `generator/` — Automated puzzle generation pipelines:
  - `daily_pipeline.py` — Daily 5×5 mini generator.
  - `generate_standard_15x15.py` — Weekly 15×15 themed CSP generator.
  - `standard_wordlist.json` — Curated crossword wordlist (Tier 1/2/3).
  - `standard_templates.json` — Verified 180° symmetric 15×15 grid templates.
- `.github/workflows/` — `daily-puzzle.yml` and `weekly-standard.yml`.

## Credits & Attribution
- **Wordlist:** Uses [Spread the Word(list)](https://www.spreadthewordlist.com/), licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
- **Creative Commons 15×15 Puzzles:** Community puzzles credited to their respective authors in `puzzles/manifest.json`.
- **Generated Puzzles:** Credited to **Crossword Duo**.
