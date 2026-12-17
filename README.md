# Daily Brew take-home: Brew Buddy (Part B) + "Where is my order?" tool (Part C)

Python 3.10+, **standard library only**: no `pip install`, nothing to set up except an API key for Part B.

## Run it in under 5 minutes

```bash
git clone <this repo> && cd daily-brew
python -m unittest discover tests          # 21 offline tests, ~1 s

# Part C: support tool (no API key needed)
python support_tool/generate_data.py       # -> support_tool/data/orders.csv (1,000) + tickets.csv (150)
python support_tool/server.py --rebuild    # -> open http://127.0.0.1:8000
python support_tool/bench.py               # 1 lakh orders: indexed vs not

# Part B: Brew Buddy (needs a free Groq key: https://console.groq.com/keys)
cp .env.example .env                       # then put your key in LLM_API_KEY
python baseline.py                         # -> results_baseline.json   (~4 min: free-tier rate limit pacing)
python brew_buddy.py                       # -> results_mine.json
python brew_buddy.py --mode retrieval      # -> results_retrieval_only.json (ablation)
python judge.py baseline                   # optional: LLM-as-judge
python judge.py mine
# mark eval/scores_hand.csv by hand (1 = good, 0 = bad), then:
python measure.py                          # -> prints the table, writes results/report.md
```
No key? `LLM_PROVIDER=mock python brew_buddy.py` (PowerShell: `$env:LLM_PROVIDER="mock"; python brew_buddy.py`) runs the whole pipeline offline with fake answers (for checking the code only; `measure.py` labels those numbers as MOCK).

---

## Part B: Brew Buddy, cheaper without getting worse

### What I built (on top of `baseline.py`, which is kept almost as given)
Each question goes through the cheapest step that can answer it:

| Step | What | Why |
|---|---|---|
| 1. Skip the LLM for order status | `router.py` regexes catch "my order hasn't arrived", "order kab aayega?"… and reply with a fixed message: ask for the order number, hand over to support. | KB rule kb-004 says that is *all* the bot may do for order status, so an LLM call adds cost and risk (it might invent a status) and nothing else. |
| 2. Retrieval (BM25) | `retrieval.py`: send the top 3 KB entries, not all 18. Entries under 35% of the best score are dropped. Medical questions always get kb-003 (health safety) pinned in. | The KB is the bulk of every baseline prompt. BM25 is free, instant, deterministic and easy to debug on 18 short entries; customers use the same words the KB does. |
| 3. Skip the LLM when nothing matches | If no KB entry scores at all ("Who won the IPL?"), reply with a fixed "not sure, want support?" message. | The baseline prompt's answer to this is the same sentence; no need to pay for it. |
| 4. Model routing | Small model (`gpt-oss-20b`) by default; big model (`gpt-oss-120b`) only for medical questions and upset customers. | Those are the answers where a mistake costs most (safety, churn). Everything else is a lookup of 1–3 facts. |

Two small additions for quality: a `keywords:` line on each KB entry (search aliases, e.g. "shelf life, how long, last" on the storage entry), and a ~45-word Hinglish→English map ("kitne din chalega" → "how long days last") so Hinglish questions retrieve the right entry. The prompt is the baseline prompt plus 4 rules (no medical advice in detail, reply in the customer's language, apologise if upset, keep it short).

### Results

Real run on Groq, 16 Dec 2026 (`results_*.json`, full per-question breakdown in `results/report.md`):

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | LLM calls | Good answers, hand (out of 15) | Good answers, LLM judge (out of 15) |
|---|---|---|---|---|---|---|---|
| Baseline (whole KB, gpt-oss-120b) | 1483 | 74 | 47.71 | 1.03 | 15 / 15 | 14 | 15 |
| Retrieval only (ablation, gpt-oss-120b) | 345 | 61 | 13.83 | 0.96 | 15 / 15 | 12 | 14 |
| **Mine** (skip + retrieval + routing) | **277** | **52** | **6.86** | **0.73** | **12 / 15** | **15** | **15** |

**Mine is ~86% cheaper per question than the baseline (₹6.86 vs ₹47.71 per 1,000) with no drop in quality: 15/15 good answers by hand vs 14/15 for the baseline.** Avg latency for Mine counts the 3 template answers as ~0 s; over LLM calls only it is 0.92 s (baseline 1.03 s). Average tokens for Mine include the 3 template answers as 0 tokens.

Where the saving comes from:
- **Retrieval** does most of it: input tokens 1483 → 345 (−77%), cost ₹47.71 → ₹13.83.
- **Skipping the LLM + small model** halves what is left: ₹13.83 → ₹6.86. 3 of 15 questions need no LLM at all; 10 of the remaining 12 go to the small model.

What the answers showed (read all 45 by hand):
- The ablation answered "My order hasn't arrived" with "share your order number so *I* can check the status", and the angry customer with "share your order number **or the email you used**". The bot can't do either and does not hand over to support as kb-004 requires. The order-status template in Mine fixes both by design.
- Mine's pregnancy answer (Q3) is correct but terse ("I'm not sure; please check with your doctor…"); the "keep it short" rule costs some warmth there.
- Mine's Pune-shop answer (Q10) adds "we currently ship all orders online", which the KB does not literally say. Harmless here, but it is the small model filling a gap.
- **The LLM judge is lenient.** It passed all 15 for both Baseline and Mine, and in the ablation it caught Q5 but passed Q7, which has the same problem. So the judge is a cross-check only; the hand column is the real score. A 15-question set where both versions get ~everything right also can't show small quality differences. A bigger, harder eval is the first next step.

**Cost formula** (`measure.py`), per answer, using the price of the model that actually answered:
`cost ₹ = (input_tokens × input $/1M + output_tokens × output $/1M) / 1,000,000 × ₹ per $`,
then "per 1,000 questions" = mean × 1,000. Template answers cost ₹0.
Prices (Groq, from console.groq.com/docs/models on 16 Dec 2026, in `pricing.json`): gpt-oss-120b $0.33 in / $0.71 out, gpt-oss-20b $0.17 in / $0.36 out per 1M tokens; 1 USD = ₹88.

**API spend for this whole assignment:** ₹0 billed (Groq free tier). At list prices the three runs above (45 answers) come to about ₹1, and the 45 judge calls to well under ₹1 more.

**How to read it honestly**
- Token counts come from the provider's `usage` field, not estimates. gpt-oss models reason before answering and bill that as output tokens; `reasoning_effort=low` keeps it small but it *is* counted.
- Latency excludes time spent sleeping for the free tier's rate limit (recorded per call). "Avg latency" for Mine includes the instant template answers; `measure.py` also prints LLM-only latency so that is not hidden.
- The **ablation row** (retrieval + new prompt, big model, no routing/skipping) separates how much of the saving comes from retrieval vs. routing.
- The router rules were written while looking at these 15 questions, which flatters "Mine". To check that, `tests/test_brew_buddy.py` runs the rules on ~35 paraphrases that are *not* in the eval set. A bigger held-out set is the first thing I'd add (see below).
- "Good" = has every "must" and no "must not" from `eval/expected.md`, marked by hand. The LLM judge (`judge.py`) is a cross-check; where it disagrees with my marks I read its reason.

### Bonus: launching in Dubai without copy-pasting
Make the market a parameter instead of a fork. `markets/in.json` and `markets/ae.json` hold what differs: currency and prices (₹540 vs AED x), delivery promise (India 3–7 business days; UAE e.g. 1–3), COD limits, support hours, languages (`["en","hi"]` vs `["en","ar"]`). The KB splits into `kb/common/` (brewing, storage, caffeine, health: the same everywhere) and `kb/<market>/` (offers, delivery, payments), and an entry with the same id in the market folder overrides the common one. `answer(question, market="ae")` loads that market's index; templates (order status, no-match) become per-language strings in the market file; the router gets an Arabic keyword list next to the Hinglish one. Pricing and eval also go per market (`eval/ae/questions.txt` with Arabic and English questions), so the same `measure.py` proves each market separately.

---

## Part C: "Where is my order?" support tool

`python support_tool/server.py --rebuild` → http://127.0.0.1:8000 (works at 375 px wide).

- **Open tickets**: each open ticket with the customer's latest order, flags, and a **suggested reply picked by status** (packed / packed too long / shipped / shipped > 7 days / delivered / delivered-but-damaged / returned / no order found). The reply is an editable textbox; **Mark as sent** saves the edited text and marks the ticket replied (it does not message anyone). Flagged tickets are listed first. Follow-ups ("any update??") are answered using all of that customer's open messages, so the context of their first message is not lost.
- **Search**: phone (any format: `+91 98765 00011`, `098765-00011`), order ID (any case) or AWB → all of that customer's orders, newest first, plus their tickets.
- **Flags**: orders shipped > 7 days ago and not delivered; customers with > 1 open ticket. Extra flag of my own: packed > 3 days and not shipped (the KB promises shipping in 1–2 business days).

**Data.** `generate_data.py` keeps the 4 given orders and 2 given tickets exactly, then generates 996 orders and 148 tickets that follow the dates (an order is only "delivered" if its delivery date has passed; ~7% slow, ~1.5% stuck, ~4% returned), with repeat customers, real metro pin codes, unique AWBs per courier, and 10 customers who send a follow-up. It is seeded, so the output is the same every run.
I **added two columns**, `shipped_at` and `delivered_at`: "shipped more than 7 days ago" can't be computed from `created_at` alone. The 4 given rows don't have them, so for those the tool uses `created_at` and labels the flag "approx".

**Why templates, not an LLM, for replies:** order replies must have exact IDs, AWBs and dates; templates are free, instant and can't invent a refund policy; the agent edits before sending anyway.

### If we had 1 lakh orders, would search still be fast?
Yes, because the data is in SQLite with B-tree indexes on exactly the columns we search by. Measured with `python support_tool/bench.py` (100,000 orders, 500 random lookups each, this laptop):

| Lookup | No index (ms) | With index (ms) | SQLite plan with index |
|---|---|---|---|
| phone, all orders newest first | 9.57 | 0.025 | `SEARCH orders USING INDEX idx_orders_phone (customer_phone=?)` |
| order ID | 0.014 | 0.014 | primary key |
| AWB | 10.75 | 0.013 | `SEARCH orders USING INDEX idx_orders_awb (awb=?)` |

Without an index every lookup scans all rows (O(n)), and the phone query also sorts. With an index it is a B-tree lookup (O(log n)). The phone index is **composite `(customer_phone, created_at)`**, so the rows come out already in date order and the "newest first" needs no extra sort step (the plan has no `TEMP B-TREE FOR ORDER BY`). The flag query uses `(status, shipped_at)` and open tickets use `(status, customer_phone)`. 10 ms would still feel fast to one agent, but it grows linearly with data and multiplies with many agents and the tickets page (one lookup per ticket), so the indexes matter. Beyond a few million rows or many concurrent writers I'd move the same schema to Postgres.

---

## What I'd do with another week
1. **A bigger, held-out eval**: 50–100 real (anonymised) customer messages, split into "tune" and "test" sets, so router rules are never judged on the questions they were written for.
2. **Connect Part B to Part C**: when a customer gives an order ID, Brew Buddy looks it up in the SQLite DB and answers with the real status, instead of only handing over.
3. **Caching** answers for repeated questions (normalised text → answer, expiring when the KB changes). Real traffic repeats a lot ("how long does it last"); our 15 distinct eval questions can't show that, so I didn't claim it.
4. Compare BM25 with small embeddings on Hinglish and misspellings; calibrate the LLM judge against more hand marks.
5. Support tool: login, audit log of who sent what, real WhatsApp/email sending behind an approval step, and courier tracking via their APIs.

## Repo map
See `CLAUDE.md` for the layout, commands and rules given to the AI tool. AI mistakes and decisions: `AI_NOTES.md`. Raw AI session logs: `ai-logs/`.
