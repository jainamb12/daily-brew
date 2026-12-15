"""retrieval.py: BM25 search over the /kb entries, written by hand (no dependencies).

Why BM25 and not embeddings: the KB is ~20 short entries, customers use the same
words the KB uses ("cold brew", "caffeine", "refund"), and BM25 is free, instant,
deterministic and easy to debug. The weak spot is Hinglish and paraphrases, so:
  - each KB entry has a `keywords:` line (search aliases, written by us), and
  - a small Hinglish -> English word map is applied to the question.
"""
import glob
import math
import re

STOPWORDS = set("""a an the is are am was were be been do does did i me my we our you your it its
of to in on at for with and or but if so can could would should will shall how what which who whom
this that these those there here from by about into than then them they he she his her has have had
not no yes any some all just very please hi hello hey also get got one""".split())

# Hinglish -> English. Only words that change retrieval; kept short on purpose.
HINGLISH = {
    "kitne": "how long", "din": "days", "chalega": "last", "chalegi": "last", "tikega": "last",
    "kaise": "how", "banaye": "make", "banayein": "make", "banau": "make", "banana": "make",
    "rakhe": "store", "rakhna": "store", "rakhu": "store", "thanda": "cold", "garam": "hot",
    "doodh": "milk", "cheeni": "sugar", "kitna": "how much", "kitni": "how much", "paisa": "price",
    "daam": "price", "wapas": "return", "toota": "broken", "tuta": "broken", "kharab": "damaged",
    "bacche": "children", "bachche": "children", "garbh": "pregnancy", "dawai": "medicine",
    "dawa": "medicine", "chhoot": "discount", "aaya": "arrived", "pahuncha": "arrived",
    "mila": "received", "nahi": "not", "nahin": "not", "kab": "when",
}


def stem(word):
    """Very light stemmer: opened/opening/opens -> open, bottles -> bottle.
    (No "es" rule: it turned "bottles" into "bottl" but left "bottle" alone.)"""
    for suffix in ("ing", "ed", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    expanded = []
    for w in words:
        expanded.extend(HINGLISH.get(w, w).split())
    return [stem(w) for w in expanded if w not in STOPWORDS]


def parse_entry(raw):
    """KB files are `key: value` lines (id, topic, keywords, text)."""
    entry = {}
    for line in raw.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            entry[key.strip()] = value.strip()
    return entry


def load_entries(pattern="kb/*"):
    return [parse_entry(open(p, encoding="utf-8").read()) for p in sorted(glob.glob(pattern))]


class BM25:
    def __init__(self, entries, k1=1.5, b=0.75):
        self.entries = entries
        self.k1, self.b = k1, b
        # Index topic + keywords + text, so search aliases count.
        self.docs = [tokenize(f"{e.get('topic', '')} {e.get('keywords', '')} {e.get('text', '')}")
                     for e in entries]
        self.avgdl = sum(len(d) for d in self.docs) / len(self.docs)
        n = len(self.docs)
        df = {}
        for d in self.docs:
            for term in set(d):
                df[term] = df.get(term, 0) + 1
        self.idf = {t: math.log((n - f + 0.5) / (f + 0.5) + 1) for t, f in df.items()}

    def score(self, query_tokens, doc):
        s = 0.0
        for t in set(query_tokens):
            if t not in self.idf:
                continue
            tf = doc.count(t)
            if tf:
                s += self.idf[t] * tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * len(doc) / self.avgdl))
        return s

    def search(self, query, k=3):
        """Top-k (entry, score) pairs with score > 0, best first."""
        q = tokenize(query)
        scored = [(e, self.score(q, d)) for e, d in zip(self.entries, self.docs)]
        scored = [x for x in scored if x[1] > 0]
        scored.sort(key=lambda x: -x[1])
        return scored[:k]
