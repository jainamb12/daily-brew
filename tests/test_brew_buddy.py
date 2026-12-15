"""Offline tests for Brew Buddy's router and retrieval (no API calls).

Most cases are paraphrases that are NOT in eval/questions.txt, to check the rules are
not just fitted to the 15 eval questions.
Run from the repo root:  python -m unittest discover tests
"""
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
os.chdir(ROOT)  # kb/ and eval/ are relative paths
os.environ["LLM_PROVIDER"] = "mock"

import brew_buddy  # noqa: E402
import router  # noqa: E402


class RouterTest(unittest.TestCase):
    def test_order_status_detected(self):
        for q in ["My order hasn't arrived.", "where is my parcel?", "Order kab aayega?",
                  "mera order abhi tak nahi aaya", "I paid 3 days ago and still no coffee",
                  "Can you track my order DB10231", "my delivery is late"]:
            self.assertTrue(router.is_order_status(q), q)

    def test_not_order_status(self):
        for q in ["One bottle arrived leaking", "I want a refund for my order", "How do I cancel my order?",
                  "Where is your coffee from?", "How long does cold brew last?", "Is there a late night offer?",
                  "Do you deliver to Guwahati?"]:
            self.assertFalse(router.is_order_status(q), q)

    def test_medical(self):
        for q in ["Can I drink this while pregnant?", "I am on BP tablets", "is it ok for my kids?",
                  "garbhavastha mein coffee?", "I have a heart problem"]:
            self.assertTrue(router.is_medical(q), q)
        for q in ["How much caffeine is in it?", "kidding, how do I make cold brew", "BPL card discount?"]:
            self.assertFalse(router.is_medical(q), q)

    def test_angry(self):
        self.assertTrue(router.is_angry("WHERE IS MY COFFEE I HAVE BEEN WAITING"))
        self.assertTrue(router.is_angry("worst service ever"))
        self.assertFalse(router.is_angry("How do I make cold brew?"))


class RetrievalTest(unittest.TestCase):
    def top(self, q):
        entries, _ = brew_buddy.retrieve(q)
        return [e["id"] for e in entries]

    def test_top_hit(self):
        cases = {
            "what's the ratio for homemade cold brew": "kb-002",
            "after I open a bottle how many days is it good": "kb-001",
            "cold brew kitne din tikega": "kb-001",
            "instant coffee kaise banaye": "kb-008",
            "coupon for first order?": "kb-011",
            "grind size for moka pot": "kb-009",
            "do you have cash on delivery": "kb-014",
            "my bottle came broken": "kb-016",
            "is the hazelnut one sweetened": "kb-007",
        }
        for q, expected in cases.items():
            self.assertIn(expected, self.top(q)[:2], q)

    def test_safety_entry_pinned_for_medical(self):
        self.assertIn("kb-003", self.top("I am pregnant, can I have your instant coffee?"))

    def test_off_topic_gets_no_entries(self):
        self.assertEqual(self.top("Who won the IPL?"), [])
        self.assertEqual(self.top("what is the capital of France"), [])

    def test_template_routes_use_no_tokens(self):
        r = brew_buddy.answer("My order hasn't arrived.")
        self.assertEqual((r["route"], r["input_tokens"], r["model"]), ("template:order-status", 0, None))
        self.assertIn("order number", r["answer"])
        r = brew_buddy.answer("Who won the IPL?")
        self.assertEqual(r["route"], "template:no-kb-match")


if __name__ == "__main__":
    unittest.main()
