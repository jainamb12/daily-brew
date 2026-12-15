"""router.py: cheap, rule-based checks that run BEFORE any LLM call.

Each rule is a small regex so it is easy to read, test and fix. They are tuned to be
conservative: when a rule is unsure it does nothing and the question goes to the LLM.
"""
import re

_ORDER_NOUN = r"\b(order|parcel|package|delivery|shipment|coffee|cold brew|pack)\b"
# Strong signals: enough on their own.
_STATUS_STRONG = (r"where('?s| is)\s+(my|mera|meri)\b|\border status\b|\btrack(ing)?\b.*\b(order|parcel|package)\b"
                  r"|\b(order|parcel|package)\b.*\b(kab aayega|kab aaega|nahi aaya|nahin aaya|nahi mila|nahin mila|kahan? hai)\b")
# Weak signals: need an order word ("order", "coffee"...) or "my/paid" as well.
_STATUS_WEAK = (r"(hasn'?t|has not|haven'?t|have not|not|never|yet to)\s+(been\s+)?(arrived?|come|received?|delivered)"
                r"|\bstill no\b|\blate\b|\bdelayed\b|\bnahi aaya\b|\bnahin aaya\b|\bnahi mila\b")
# Questions about a problem WITH a delivered item go to the LLM (returns/refund policy).
_NOT_STATUS = r"(return|refund|leak|damage|broken|wrong item|cancel|replace|expired)"

_MEDICAL = (r"(pregnan|breastfeed|nursing|heart|blood pressure|\bbp\b|hypertension|medicine|medication"
            r"|tablet|diabet|anxiety|insomnia|acidity|ulcer|doctor|\bchild|\bkids?\b|\bteens?\b"
            r"|garbh|\bdawai?\b|bacche|bachche)")

_ANGRY = (r"(worst|ridiculous|pathetic|useless|fraud|scam|cheat|angry|furious|unacceptable"
          r"|disgusting|terrible|horrible|bakwas|ghatiya|bekar|!!+)")

_HINGLISH = r"\b(hai|kya|mera|meri|mujhe|nahi|nahin|kab|kitne|kitna|kaise|kaha|kahan|mein|aur|chalega|banaye)\b"


def is_order_status(q):
    q = q.lower()
    if re.search(_NOT_STATUS, q):
        return False
    if re.search(_STATUS_STRONG, q):
        return True
    return bool(re.search(_STATUS_WEAK, q)) and bool(re.search(_ORDER_NOUN, q) or re.search(r"\b(my|mera|meri|paid)\b", q))


def is_medical(q):
    return bool(re.search(_MEDICAL, q.lower()))


def is_angry(q):
    letters = [c for c in q if c.isalpha()]
    shouting = sum(c.isupper() for c in letters) / max(len(letters), 1) > 0.5 and len(letters) > 10
    return shouting or bool(re.search(_ANGRY, q.lower()))


def is_hinglish(q):
    return len(re.findall(_HINGLISH, q.lower())) >= 1


ORDER_STATUS_REPLY_EN = (
    "{sorry}Orders usually ship in 1–2 business days and arrive in 3–7 business days, depending on "
    "your pin code. Please share your order number (it starts with DB, e.g. DB10231) and I'll hand "
    "you over to our support team, who can check the exact status for you."
)
ORDER_STATUS_REPLY_HI = (
    "{sorry}Orders aam taur par 1–2 business days mein ship hote hain aur pin code ke hisaab se "
    "3–7 business days mein deliver hote hain. Apna order number (DB se shuru hota hai, jaise DB10231) "
    "share kijiye, main aapko support team se connect kar deta hoon jo exact status check karegi."
)
NO_MATCH_REPLY = (
    "I'm not sure about that one. I can help with Daily Brew coffee, brewing, offers and orders. "
    "Would you like me to connect you to our support team?"
)


def order_status_reply(q):
    angry = is_angry(q)
    if is_hinglish(q):
        sorry = "Der ke liye maafi chahte hain. " if angry else "Sorry for the wait! "
        return ORDER_STATUS_REPLY_HI.format(sorry=sorry)
    sorry = "I'm really sorry for the delay and the frustration. " if angry else "Sorry for the wait! "
    return ORDER_STATUS_REPLY_EN.format(sorry=sorry)
