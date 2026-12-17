"""measure.py: turns results_*.json into the README comparison table.

Cost formula (per answer):
    cost_inr = (input_tokens * input_price + output_tokens * output_price) / 1_000_000 * usd_to_inr
using the price of the model that actually answered (template answers cost 0).
"Est. cost per 1,000 questions" = mean cost per answer * 1000.

Good answers come from eval/scores_hand.csv (you mark 1/0 by hand) and, if present,
eval/judge_<version>.json (LLM judge, bonus). Writes results/report.md and prints the table.
"""
import csv
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # "₹" on Windows consoles

VERSIONS = [  # (label, results file, key used in scores_hand.csv / judge file)
    ("Baseline", "results_baseline.json", "baseline"),
    ("Retrieval only (ablation)", "results_retrieval_only.json", "retrieval_only"),
    ("Mine", "results_mine.json", "mine"),
]


def load_json(path):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else None


def cost_inr(row, pricing):
    if not row.get("model"):
        return 0.0
    p = pricing["models"].get(row["model"])
    if p is None:
        raise SystemExit(f"No price for model {row['model']!r} in pricing.json")
    return (row["input_tokens"] * p["input"] + row["output_tokens"] * p["output"]) / 1e6 * pricing["usd_to_inr"]


def hand_scores():
    path = "eval/scores_hand.csv"
    if not os.path.exists(path):
        return {}
    out = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        for key, value in r.items():
            # key None = extra columns from an unquoted comma in the notes; ignore them
            if key not in (None, "id", "question", "notes") and value and value.strip() in ("0", "1"):
                out.setdefault(key, {})[int(r["id"])] = int(value)
    return out


def write_scoring_sheet():
    """results/answers_for_scoring.md: each question with its rubric line and every version's answer,
    so marking eval/scores_hand.csv by hand means reading one file top to bottom."""
    import re
    rubric = {}
    for line in open("eval/expected.md", encoding="utf-8"):
        m = re.match(r"^(\d+)\.\s+(.*)", line.strip())
        if m:
            rubric[int(m.group(1))] = m.group(2)
    loaded = [(label, key, load_json(path)) for label, path, key in VERSIONS if load_json(path)]
    if not loaded:
        return
    out = ["# Answers for hand scoring\n",
           "For each question: read the rubric, then put 1 (good) or 0 (bad) for each version in "
           "`eval/scores_hand.csv` (column = the name in brackets). Good = every MUST is there and no MUST NOT.\n"]
    for i in range(len(loaded[0][2])):
        out.append(f"\n---\n\n## Q{i + 1}. {loaded[0][2][i]['question']}\n\n**Rubric:** {rubric.get(i + 1, '?')}\n")
        for label, key, rows in loaded:
            answer = rows[i]["answer"].replace("\n", "\n> ")
            out.append(f"\n**{label}** (`{key}`, {rows[i].get('route', 'llm:big')}):\n\n> {answer}\n")
    open("results/answers_for_scoring.md", "w", encoding="utf-8").write("".join(out))


def main():
    pricing = load_json("pricing.json")
    hand = hand_scores()
    is_mock = any(r["answer"].startswith("[mock answer")
                  for _, path, _ in VERSIONS for r in (load_json(path) or []))
    lines = ["| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) "
             "| Avg latency (s) | Avg latency, LLM calls only (s) | LLM calls | Good answers (hand) | Good answers (LLM judge) |",
             "|---|---|---|---|---|---|---|---|---|"]
    detail = []
    for label, path, key in VERSIONS:
        rows = load_json(path)
        if not rows:
            continue
        n = len(rows)
        llm_rows = [r for r in rows if r.get("model")]
        avg = lambda xs: sum(xs) / len(xs) if xs else 0.0
        costs = [cost_inr(r, pricing) for r in rows]
        scores = hand.get(key, {})
        hand_txt = f"{sum(scores.values())} / {n}" if len(scores) == n else f"not scored ({len(scores)}/{n} marked)"
        judge = load_json(f"eval/judge_{key}.json")
        judge_txt = f"{sum(1 for j in judge if j['good'])} / {n}" if judge else "-"
        lines.append(
            f"| {label} | {avg([r['input_tokens'] for r in rows]):.0f} | {avg([r['output_tokens'] for r in rows]):.0f} "
            f"| {avg(costs) * 1000:.2f} | {avg([r['latency_s'] for r in rows]):.2f} "
            f"| {avg([r['latency_s'] for r in llm_rows]):.2f} | {len(llm_rows)} / {n} | {hand_txt} | {judge_txt} |")
        detail.append(f"\n### {label}\n\n| # | Route | Model | In | Out | ₹ | Question |\n|---|---|---|---|---|---|---|")
        for i, (r, c) in enumerate(zip(rows, costs), 1):
            detail.append(f"| {i} | {r.get('route', 'llm:big')} | {r.get('model') or '-'} | {r['input_tokens']} "
                          f"| {r['output_tokens']} | {c:.4f} | {r['question'][:60]} |")

    header = ("> MOCK RUN: fake answers and estimated tokens. Do not report these numbers.\n\n" if is_mock else "")
    prices = ", ".join(f"{m}: ${p['input']}/M in, ${p['output']}/M out" for m, p in pricing["models"].items())
    report = (header + "\n".join(lines) + f"\n\nPrices used: {prices}; 1 USD = ₹{pricing['usd_to_inr']}.\n"
              + "\n## Per-question breakdown\n" + "\n".join(detail) + "\n")
    os.makedirs("results", exist_ok=True)
    open("results/report.md", "w", encoding="utf-8").write(report)
    write_scoring_sheet()
    print(header + "\n".join(lines))
    print("\nfull report -> results/report.md")


if __name__ == "__main__":
    main()
