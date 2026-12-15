"""judge.py (bonus): LLM-as-judge, as a cross-check on the hand scores, not a replacement.

For each answer it sends the question, the one-line rubric from eval/expected.md and the answer
to the BIG model, asks for strict JSON {"good": true/false, "reason": "..."} and saves
eval/judge_<version>.json. measure.py shows the count next to the hand score.

Known bias: the judge is the same model family as the baseline, so it may favour that style.
Read the reasons where judge and hand disagree; that is where the rubric or the judge is weak.

Run:  python judge.py baseline   |   python judge.py mine   |   python judge.py retrieval_only
"""
import json
import re
import sys

import llm

FILES = {"baseline": "results_baseline.json", "mine": "results_mine.json",
         "retrieval_only": "results_retrieval_only.json"}

JUDGE_PROMPT = """You grade answers from a coffee brand's customer-support bot.
You get the customer question, a rubric of what a good answer MUST and MUST NOT contain, and the bot's answer.
Mark good=true only if every MUST item is present (same meaning is fine, wording can differ, any language)
and no MUST NOT item is present. Ignore style and length. Be strict about facts and numbers.
Reply with JSON only: {"good": true or false, "reason": "<one short sentence>"}"""


def rubric_lines():
    lines = {}
    for line in open("eval/expected.md", encoding="utf-8"):
        m = re.match(r"^(\d+)\.\s+(.*)", line.strip())
        if m:
            lines[int(m.group(1))] = m.group(2)
    return lines


def main():
    version = sys.argv[1] if len(sys.argv) > 1 else "mine"
    rows = json.load(open(FILES[version], encoding="utf-8"))
    rubric = rubric_lines()
    out = []
    for i, r in enumerate(rows, 1):
        user = f"QUESTION: {r['question']}\nRUBRIC: {rubric[i]}\nBOT ANSWER: {r['answer']}"
        text, _, _ = llm.call_llm(JUDGE_PROMPT, user, model=llm.BIG_MODEL, max_tokens=300)
        m = re.search(r"\{.*\}", text, re.S)
        try:
            verdict = json.loads(m.group(0)) if m else {}
        except json.JSONDecodeError:
            verdict = {}
        good = bool(verdict.get("good"))
        out.append({"id": i, "good": good, "reason": verdict.get("reason", f"unparseable: {text[:80]}")})
        print(f"{i:2d}. {'GOOD' if good else 'bad '}  {out[-1]['reason']}")
    json.dump(out, open(f"eval/judge_{version}.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"{sum(o['good'] for o in out)}/{len(out)} good -> eval/judge_{version}.json")


if __name__ == "__main__":
    main()
