"""Synthetic examples. Run with python -B -m unittest -v test_agent."""

import json
import unittest

from agent import check


class PrizeEvidenceTests(unittest.TestCase):
    def test_words_and_digits_must_agree(self):
        text = "First place: cash prize of three thousand two hundred U.S. dollars (USD $3,200) per team."
        self.evaluate(text, expected=(3200, "team"))
        self.evaluate(text.replace("three", "four"))
        self.evaluate(text.replace("3,200", "3,300"))
        self.evaluate(text.replace("USD $", "$"))
        self.evaluate(text.replace("per team", "in vouchers"))

    def test_long_unverifiable_clause(self):
        self.evaluate("First prize of USD 900 cash per entrant " + "details " * 40)
        self.evaluate("First prize of USD " + "7" * 5100 + " in cash per entrant.")

    def test_denials_and_conditions_are_global(self):
        yes = "The winning team will receive USD 350 in cash."
        self.evaluate(yes, expected=(350, "team"))
        for negative in ["will not", "will never", "might", "won't"]:
            self.evaluate(yes.replace("will", negative))
        for condition in [
            "The award has been rescinded.", "First prize was cancelled.",
            "Subject to sponsor funding.", "Payment depends on turnout.",
            "Second prize is USD 300 cash. All awards are suspended.",
            "An additional cash payment is mandatory.",
            "The amount is net of tax.", "Only if at least five teams enter.",
        ]:
            with self.subTest(condition=condition):
                self.evaluate(yes, condition)
                self.evaluate(condition + " " + yes)

    def test_recipient_needs_payment_evidence(self):
        notice = "First prize is USD 350 in cash."
        for note in ["Each team must submit a video.", "Each player must bring ID.",
                     "Every person receives a ticket.", "One entry per team.",
                     "The winning team submits an acceptance speech."]:
            self.evaluate(notice, note, (350, "unspecified"))
        self.evaluate(notice, "Each team receives a single payment.", (350, "team"))
        self.evaluate("All members of the winning team receive USD 350 in cash apiece.",
                      expected=(350, "person"))
        self.evaluate("First Place\nUSD 350 cash per person.", expected=(350, "person"))

    def test_inline_schedule(self):
        good = "First prize is USD 900 cash per team, paid in three installments of USD 300 each."
        self.evaluate(good, expected=(900, "team"))
        self.evaluate(good.replace("300", "350"))
        self.evaluate(good.replace("three", "two"))
        self.evaluate(good.replace("USD 300", "$300"))

    def test_qualifications_before_and_after(self):
        offer = "First place: USD 8,750 cash per team."
        for change in ["Only a quarter of that is guaranteed.",
                       "That amount was paid last season.",
                       "This year the contest awards a medal only."]:
            self.evaluate(offer + " " + change)
            self.evaluate(offer, change)
            self.evaluate(change + " " + offer)

    def test_substitutions(self):
        notice = "First prize: USD 1,260 cash per team."
        for correction in ["The award is now paid entirely in store credit.",
                           "Payment consists of gift cards.",
                           "It is payable in tokens."]:
            self.evaluate(notice, correction)
            self.evaluate(correction + " " + notice)

    def test_equivalent_payment_terms(self):
        terms = "First prize: USD 940 cash per team."
        for faq in ["Payment requires sponsor approval.", "The prize is paid in vouchers.",
                    "The cash prize has been abolished.", "Is it payable in cash? No. A medal is the sole prize.",
                    "Payment is made exclusively in vouchers."]:
            self.evaluate(terms, faq)
        self.evaluate(terms, "This prize is guaranteed in full.", (940, "team"))
        self.evaluate(terms.replace("per team", "per person"), "The cash award is for the whole team.")
        for rule in ["The winning team members receive USD 650 cash each.",
                     "The winning team receives USD 650 in cash for each of its members."]:
            self.evaluate(rule, expected=(650, "person"))

    def evaluate(self, rules, faq="", expected=(None, None)):
        result = check(rules, faq)
        self.assertEqual((result["usd"], result["unit"]), expected, result)
        self.assertEqual(set(result), {"usd", "unit", "reason", "steps", "events"})
        self.assertEqual(json.loads(json.dumps(result)), result)
        self.assertTrue(result["reason"].endswith("."))
        for event in result["events"]:
            self.assertTrue(event["decision"].endswith("."))
            self.assertTrue(0 < len(event["quote"]) <= 260)
            self.assertIn(event["quote"], {"rules": rules, "faq": faq}[event["source"]])
        if expected[0] is not None:
            self.assertTrue(result["events"])
            self.assertIn("human approval", result["reason"])
        return result

    def test_first_amount_only(self):
        examples = [
            ("First prize: USD 2,026 in cash.", 2026, "unspecified"),
            ("Grand prize: 1,700 USD cash per person.", 1700, "person"),
            ("1st place: US$860.00 in cash per team member.", 860, "person"),
            ("First place: USD 1,200 cash + USD 350 credits.", 1200, "unspecified"),
            ("Second prize: USD 80 cash, first prize: USD 130 cash.", 130, "unspecified"),
            ("First prize: USD 860 cash per team, paid in two installments of USD 430.", 860, "team"),
            ("Last year, first place won USD 900 cash. First place now earns USD 570 cash.", 570, "unspecified"),
            ("Teams can enter. First prize: USD 510 cash.", 510, "unspecified"),
        ]
        for text, amount, unit in examples:
            with self.subTest(text=text):
                self.evaluate(text, expected=(amount, unit))

    def test_no_guesses(self):
        for excerpt in [
            "", "First prize: USD 500.", "First prize: USD 9,600 cash prize pool.",
            "Second place: USD 450 in cash.", "Grand prize: USD 450 cash voucher.",
            "First prize: $900 cash.", "First prize: CAD $900 cash.",
            "First prize: USD 8k cash.", "First prize: USD 1.95 in cash.",
            "First prize: USD 1,000–2,000 in cash.", "First prize: up to US$900 in cash.",
            "First prize: USD 700 cash to U.S. residents only.",
            "First prize: USD 600 cash. Awards are not guaranteed.",
            "First prize: USD 500 cash per team or USD 180 cash per person.",
            "First place: USD 770 cash in the student category.",
            "The 2021 first prize: USD 400 cash.", "First prize: USD 100 in cash (50 per member).",
            "First prize: USD 300 cash and equipment.", "First prize: USD 1 million cash.",
        ]:
            with self.subTest(excerpt=excerpt):
                self.evaluate(excerpt)

    def test_conditional_routes_and_exact_quotes(self):
        rules = "First place includes a medal and cash."
        faq = "How much is the first prize? USD 640 in cash per person."
        result = self.evaluate(rules, faq, (640, "person"))
        self.assertIn("Seek FAQ amount", result["steps"])
        self.assertEqual([e["source"] for e in result["events"]], ["rules", "faq", "faq"])
        result = self.evaluate("First prize: USD 640 cash.", "One payment per team.", (640, "team"))
        self.assertIn("Seek FAQ recipient", result["steps"])
        result = self.evaluate("First prize: up to USD 600 cash.", faq)
        self.assertTrue(all(e["source"] == "rules" for e in result["events"]))
        self.assertIn("Stop on unresolved rules", result["steps"])

    def test_questions_do_not_assert_facts(self):
        self.evaluate("First prize includes cash.", "Is first prize USD 700 in cash?")
        self.evaluate("First prize: USD 380 cash.", "Is first prize paid in cash? No.")
        self.evaluate("First prize: USD 810 cash per team.",
                      "Is USD 810 cash paid per person? No. One payment for the entire team.", (810, "team"))

    def test_reconcile_before_drafting(self):
        rules = "The first-place team earns USD 900 in cash."
        for faq in [
            "The award is paid per person.", "First prize: USD 950 cash.", "No cash is available.",
            "Payment is in Canadian dollars only.", "The award is provisional.", "It is USD 800.",
            "The first prize is a gift card.", "First prize is paid in the winner's local currency.",
            "Winners only receive vouchers.", "No prize money will be paid.",
        ]:
            with self.subTest(faq=faq):
                result = self.evaluate(rules, faq)
                self.assertIn("Cross-check FAQ", result["steps"])
        self.evaluate(rules, "Second place receives USD 430 per person in cash.", (900, "team"))
        self.evaluate(rules, rules, (900, "team"))

    def test_no_state_reuse(self):
        self.evaluate("First prize: USD 350 cash per person.", expected=(350, "person"))
        self.evaluate("First prize: USD 350 cash.", expected=(350, "unspecified"))
        self.evaluate("The prize is a clock.")

    def test_prize_retractions_and_unrelated_corrections(self):
        rules = "First place: USD 3,000 in cash per team."
        for sentence in ["The cash figure was printed in error.", "The published amount is a typo.",
                         "The corrected payout is pending.", "The listed amount is a printing error."]:
            with self.subTest(sentence=sentence):
                result = self.evaluate(rules, sentence)
                self.assertIn("correction", result["reason"])
        self.evaluate(rules, "Correction: the awards dinner has moved to Friday.", (3000, "team"))

    def test_stage_and_non_cash_values(self):
        result = self.evaluate("The qualifying round pays USD 350 cash for first place.")
        self.assertIn("stage-specific", result["reason"])
        self.evaluate("First prize: US$530 cash in the regional final.")
        self.evaluate("First prize: US$530 cash.", "The amount only covers the qualifier.")
        result = self.evaluate("The grand prize is a bicycle valued at USD 800.")
        self.assertIn("goods or services", result["reason"])
        self.evaluate("The prize pool is USD 9,000. First prize is USD 800 cash per team.",
                      expected=(800, "team"))

    def test_scheduled_payments_need_an_independent_total(self):
        rules = "First place pays USD 800 cash for each player."
        schedule = "The winner receives USD 300 at the ceremony and USD 500 after verification."
        result = self.evaluate(rules, schedule, (800, "person"))
        self.assertIn("scheduled payments match", result["events"][-1]["decision"])
        self.evaluate(rules, schedule.replace("500", "501"))
        self.evaluate(rules, schedule.replace("USD 500", "$500"))
        self.evaluate(rules, schedule.replace("after verification", "in travel vouchers"))
        self.evaluate("The first prize includes cash.", schedule)
        self.evaluate("First place: USD 400 cash per competitor.", expected=(400, "person"))


if __name__ == "__main__":
    unittest.main()
