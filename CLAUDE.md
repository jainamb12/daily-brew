# CLAUDE.md: context for AI coding tools working in this repo

Take-home for a D2C coffee brand, "Daily Brew" (made up). Two parts:
- **Part B**: make the "Brew Buddy" support chatbot cheaper without making answers worse, and prove it with numbers.
- **Part C**: "Where is my order?" internal web tool for the support team.

## Layout
```
kb/                 one KB entry per file: id / topic / keywords / text lines
eval/               questions.txt (15, frozen), expected.md (rubric, 1 line per question),
                    scores_hand.csv (human marks 1/0), judge_*.json (LLM judge output)
llm.py              the ONLY place that calls an LLM (OpenAI-compatible HTTP, stdlib urllib)
baseline.py         starter code; keep it close to the original, changes marked "CHANGED"
retrieval.py        hand-written BM25 + Hinglish word map
router.py           regex rules: order-status, medical, angry, Hinglish; fixed reply templates
brew_buddy.py       the improved bot (skip-LLM -> retrieval -> routing)
measure.py          builds the comparison table from results_*.json + pricing.json
judge.py            bonus LLM-as-judge
pricing.json        model prices (USD / 1M tokens) and USD->INR; the only place prices live
support_tool/       Part C: generate_data.py, db.py (SQLite + queries), replies.py, server.py, static/index.html, bench.py
tests/              unittest, offline (LLM_PROVIDER=mock), no network
```

## Commands (run from repo root)
- Tests: `python -m unittest discover tests` (must pass before any commit)
- Part B: `python baseline.py`, `python brew_buddy.py`, `python brew_buddy.py --mode retrieval`, `python measure.py`
- Offline dry run: set `LLM_PROVIDER=mock`. Mock numbers are fake: never put them in the README.
- Part C: `python support_tool/generate_data.py`, then `python support_tool/server.py --rebuild` -> http://127.0.0.1:8000
- Benchmark: `python support_tool/bench.py`

## Conventions
- Python 3.10+, **standard library only**. No pip installs; ask before adding a dependency.
- Windows is the dev machine: always pass `encoding="utf-8"` to open(); console output has "₹".
- Keep functions small and readable; the author must be able to explain every line in a live review.
- Prefer explicit rules with a comment saying *why* over clever code.

## Do not
- Do not commit `.env` or any API key. Keys only come from env vars / `.env`.
- Do not edit `eval/questions.txt` or `eval/expected.md` to make a version look better.
  Tuning rules on the eval questions is overfitting: add paraphrases to tests/ instead.
- Do not hand-edit `results_*.json`. The marks in `eval/scores_hand.csv` are made by the human, not the AI.
- Do not change the 4 sample orders / 2 sample tickets in `support_tool/data/seed_*.csv`.
- Do not make the support tool listen on 0.0.0.0 (it has customer phone numbers and no login).
- Do not render customer text with innerHTML without `esc()` (XSS).
- Do not let templates promise anything the KB does not (refund times, free re-ship, etc.).
