# baseline.py: the naive version. Sends the WHOLE knowledge base every time.
# Kept as close to the starter code as possible. Changes (marked "CHANGED"):
#   - call_llm is plugged into llm.py and always uses the BIG model.
#   - each result also records the model and retry count, and latency excludes
#     time spent sleeping for rate limits (so it measures the model, not the free tier).
import glob, time, json
import llm  # CHANGED


def load_kb():
    text = ""
    for path in sorted(glob.glob("kb/*")):
        text += open(path, encoding="utf-8").read() + "\n"
    return text


SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""


def call_llm(system, user):
    """Plug in your provider here (Claude, OpenAI, Gemini, Groq...).
    Must return: (answer_text, input_tokens, output_tokens).
    Most provider responses include token usage; use those numbers."""
    return llm.call_llm(system, user, model=llm.BIG_MODEL)  # CHANGED


def answer(question):
    kb = load_kb()
    start = time.time()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    return {"question": question, "answer": text,
            "input_tokens": tok_in, "output_tokens": tok_out,
            "latency_s": round(time.time() - start - llm.LAST_CALL["wait_s"], 2),  # CHANGED
            "model": llm.LAST_CALL["model"], "retries": llm.LAST_CALL["retries"]}  # CHANGED


if __name__ == "__main__":
    questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
    results = [answer(q) for q in questions]
    # CHANGED: encoding="utf-8". Without it, Windows writes with cp1252 and crashes on "₹".
    json.dump(results, open("results_baseline.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
