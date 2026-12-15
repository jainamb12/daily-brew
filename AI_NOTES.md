# AI_NOTES

> **DRAFT. Rewrite in your own words before submitting.** Every item below really happened
> in the first build session (see `ai-logs/`), but the assignment asks what *you* caught and
> what *you* decided. Keep the ones you have checked yourself, add anything you catch while
> running Part B with a real key (that is the most likely place for real model mistakes),
> and write the "decision against the AI" section yourself: it has to be your call.

## Places where the AI got something wrong or sub-optimal

**1. Picked models that are no longer on the free tier.**
The first plan used Groq's Llama 3.1 8B / Llama 3.3 70B with prices from memory. Checking
console.groq.com/docs/models showed both are now "Enterprise / Contact sales". Switched to
`openai/gpt-oss-20b` and `openai/gpt-oss-120b` and moved prices into `pricing.json` with the
date they were read. Side effect caught at the same time: gpt-oss models bill hidden reasoning
as output tokens, so `reasoning_effort=low` is set and the README says those tokens are counted.

**2. The order-status rule would have hijacked unrelated questions.**
The first regex treated "where is" + any order word ("coffee") as an order-status question,
so "Where is your coffee from?" would have got the canned "share your order number" reply,
and a bare `late` would have matched "choco*late*".
Fixed by splitting strong signals ("where is my…", "order kab aayega") from weak ones
(`\blate\b`, "not arrived") that need an order word too.
Added `tests/test_brew_buddy.py` with paraphrases that are *not* in the eval set to keep it honest.

**3. Windows encoding crashes, including one in the starter code.**
The starter `baseline.py` writes `results_baseline.json` with `open(..., "w")` and
`ensure_ascii=False`; on Windows that uses cp1252 and crashes on "₹". Then the first dry run
of `brew_buddy.py` crashed printing "₹" to the console. Fixed with `encoding="utf-8"` (marked
`CHANGED` in baseline.py) and `sys.stdout.reconfigure(encoding="utf-8")`.

**4. The `.env` reader would have silently broken the config.**
`.env.example` uses inline comments (`LLM_PROVIDER=groq   # groq | gemini…`), and the
first `.env` parser kept the comment as part of the value, so the provider would have been
`"groq   # groq | gemini…"`. Caught by loading the example file and printing what was parsed.

**5. Unrealistic generated data.**
The first `generate_data.py` gave one customer 64 orders in 90 days (uncapped Pareto weights)
and put many tickets on exactly the same final timestamp (dates were clamped). Caught by
printing distributions after generating, not by eyeballing a few rows. Fixed by capping the
weights and sampling ticket times inside the valid window.

**6. Suggested replies lost context on follow-ups / promised things the KB doesn't.**
A follow-up ticket ("Please reply, it's urgent") was answered with the "not received" template
although the same customer's first ticket said a bottle was leaking: found by reading the
tickets page in the browser. Fixed by looking at all of a customer's open messages together.
Separately, the "returned" template first offered "re-ship at no extra cost", a policy that is
not in the KB; changed to the KB's refund wording.

**7. A light stemmer rule made matching worse.**
Stripping "es" turned "bottles" into "bottl" but left "bottle" alone, so they stopped matching.
Removed the rule (comment left in `retrieval.py`).

**8. The LLM judge passes answers it should fail.**
The judge (gpt-oss-120b) gave Baseline and Mine 15/15. To test whether it can fail anything,
it was also run on the ablation, where reading the answers by hand had found two that don't
hand over to support (Q5, Q7). It failed Q5 but passed Q7 ("share your order number or the
email you used so I can check the status"). So the judge is reported only as a cross-check
next to the hand scores, and the README says so.

## A decision I made against the AI's suggestion

> **TODO (yours).** Write one real decision where you overruled the AI, and why.
> Only use something you actually decided.

## How I checked the AI's work
- Offline tests (`python -m unittest discover tests`) on the given sample rows, where the right answer is known by hand.
- Printing distributions of generated data instead of trusting it.
- `bench.py` + `EXPLAIN QUERY PLAN` to prove the indexes are used, instead of assuming.
- Clicking through the support tool at 375 px width: edit a reply, mark as sent, search by phone/AWB.
- (After the real Part B run) reading every answer against `eval/expected.md` and marking it myself; the LLM judge is only a cross-check.
