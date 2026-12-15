"""brew_buddy.py: the cheaper Brew Buddy, built on top of baseline.py.

Pipeline for each question (cheapest step first):
  1. Skip the LLM: order-status questions get a fixed "share your order number, handing
     you to support" reply. The KB says that is all the bot may do for them anyway.
  2. Retrieval: BM25 picks the 3 most relevant KB entries instead of sending all ~20.
     Medical questions always get the health-safety entry (kb-003), even if BM25 misses it.
  3. Skip the LLM again: if nothing in the KB matches at all, reply "not sure, want support?".
  4. Model routing: SMALL model by default; BIG model only for medical questions and
     upset customers, where a wrong or cold answer costs the most.

Run:  python brew_buddy.py                    -> results_mine.json
      python brew_buddy.py --mode retrieval   -> results_retrieval_only.json (ablation: step 2 only, BIG model)
      python brew_buddy.py --ask "cold brew kitne din chalega?"
"""
import argparse
import json
import time

import llm
import router
from baseline import SYSTEM_PROMPT as BASELINE_PROMPT  # build on the starter prompt, not replace it
from retrieval import BM25, load_entries

EXTRA_RULES = """
Extra rules:
- For pregnancy, heart, blood pressure, medication or children's health questions: do not say
  whether it is safe and do not suggest an amount. Tell them to consult their doctor. You may
  state facts from the knowledge base (for example caffeine per bottle).
- Reply in the customer's language and style (English, Hindi or Hinglish).
- If the customer is upset, apologise first.
- Keep it short: at most 4 sentences, or a short list for recipes.
"""
SYSTEM_PROMPT = BASELINE_PROMPT.replace("KNOWLEDGE BASE:", EXTRA_RULES.strip() + "\n\nKNOWLEDGE BASE:")

TOP_K = 3
MIN_SCORE = 1.0        # BM25 score below this counts as "no match" (see README for how it was chosen)
REL_CUTOFF = 0.35      # drop entries scoring under 35% of the best one: saves tokens on weak extras
SAFETY_ID = "kb-003"

ENTRIES = load_entries()
INDEX = BM25(ENTRIES)
BY_ID = {e["id"]: e for e in ENTRIES}


def retrieve(question):
    hits = INDEX.search(question, k=TOP_K)
    if hits:
        best = hits[0][1]
        hits = [(e, s) for e, s in hits if s >= MIN_SCORE and s >= REL_CUTOFF * best]
    chosen = [e for e, _ in hits]
    if router.is_medical(question) and SAFETY_ID not in [e["id"] for e in chosen]:
        chosen = [BY_ID[SAFETY_ID]] + chosen[: TOP_K - 1]
    return chosen, [round(s, 2) for _, s in hits]


def format_kb(entries):
    # Only id + text go to the model; topic/keywords are search aids, not facts.
    return "\n".join(f"[{e['id']}] {e['text']}" for e in entries)


def answer(question, mode="full"):
    start = time.time()
    base = {"question": question, "input_tokens": 0, "output_tokens": 0, "model": None,
            "retries": 0, "kb_ids": [], "scores": []}

    if mode == "full" and router.is_order_status(question):
        return {**base, "answer": router.order_status_reply(question), "route": "template:order-status",
                "latency_s": round(time.time() - start, 3)}

    entries, scores = retrieve(question)
    base.update(kb_ids=[e["id"] for e in entries], scores=scores)

    if mode == "full" and not entries:
        return {**base, "answer": router.NO_MATCH_REPLY, "route": "template:no-kb-match",
                "latency_s": round(time.time() - start, 3)}

    if mode == "full":
        hard = router.is_medical(question) or router.is_angry(question)
        model, route = (llm.BIG_MODEL, "llm:big") if hard else (llm.SMALL_MODEL, "llm:small")
    else:  # ablation: retrieval only, always the big model, like the baseline
        model, route = llm.BIG_MODEL, "llm:big"

    kb_text = format_kb(entries) if entries else "(no matching entries)"
    text, tok_in, tok_out = llm.call_llm(SYSTEM_PROMPT.format(kb=kb_text), question, model=model)
    return {**base, "answer": text, "input_tokens": tok_in, "output_tokens": tok_out, "route": route,
            "model": model, "retries": llm.LAST_CALL["retries"],
            "latency_s": round(time.time() - start - llm.LAST_CALL["wait_s"], 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["full", "retrieval"], default="full")
    ap.add_argument("--ask", help="answer one question and print it")
    args = ap.parse_args()

    if args.ask:
        print(json.dumps(answer(args.ask, args.mode), indent=2, ensure_ascii=False))
        return

    out = "results_mine.json" if args.mode == "full" else "results_retrieval_only.json"
    questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
    results = []
    for i, q in enumerate(questions, 1):
        r = answer(q, args.mode)
        print(f"{i:2d}. {r['route']:<22} in={r['input_tokens']:<5} out={r['output_tokens']:<4} {q[:50]}")
        results.append(r)
    json.dump(results, open(out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("done:", len(results), "questions ->", out)


if __name__ == "__main__":
    main()
