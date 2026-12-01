"""Unit tests for the Theory of Computation ATM PIN Verification DFA."""

from __future__ import annotations

import unittest

from toc_atm import ALPHABET, AtmPinDFA, validate_pin_format


class AtmPinDfaTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dfa = AtmPinDFA(expected_pin="4829", max_attempts=3)

    def test_total_deterministic_transition_table(self) -> None:
        # Every (q, a) in Q x Sigma must be mapped to a valid state in Q
        self.assertEqual(len(self.dfa.states), 33)
        self.assertEqual(len(ALPHABET), 13)
        for state in self.dfa.states:
            for sym in self.dfa.alphabet:
                next_state, output = self.dfa.transition(state, sym)
                self.assertIn(next_state, self.dfa.states)
                self.assertTrue(output)

    def test_accepts_correct_pin_first_attempt(self) -> None:
        res = self.dfa.verify_pin_string("4829")
        self.assertTrue(res.accepted)
        self.assertEqual(res.final_state, "ACCESS_GRANTED")
        self.assertEqual(res.status, "ACCEPTED")

    def test_accepts_after_retry_and_clear(self) -> None:
        seq = ["4", "8", "0", "0", "ENTER", "9", "CLEAR", "4", "8", "2", "9", "ENTER"]
        res = self.dfa.run(seq)
        self.assertTrue(res.accepted)
        self.assertEqual(res.final_state, "ACCESS_GRANTED")

    def test_rejects_overflow_fifth_digit(self) -> None:
        res = self.dfa.run(["4", "8", "2", "9", "1", "ENTER"])
        self.assertFalse(res.accepted)
        self.assertEqual(res.final_state, "A2_q0")

    def test_locks_card_after_three_failed_attempts(self) -> None:
        bad = ["1", "1", "1", "1", "ENTER"]
        res = self.dfa.run(bad * 3)
        self.assertFalse(res.accepted)
        self.assertEqual(res.final_state, "CARD_LOCKED")
        self.assertEqual(res.status, "LOCKED")
        # Trap state stays locked even if correct PIN is entered afterward
        after_lock = self.dfa.run(bad * 3 + ["4", "8", "2", "9", "ENTER"])
        self.assertEqual(after_lock.final_state, "CARD_LOCKED")

    def test_cancel_terminates_session(self) -> None:
        res = self.dfa.run(["4", "8", "CANCEL", "2", "9", "ENTER"])
        self.assertFalse(res.accepted)
        self.assertEqual(res.final_state, "SESSION_CANCELLED")
        self.assertEqual(res.status, "CANCELLED")

    def test_pin_regex_validation(self) -> None:
        self.assertTrue(validate_pin_format("0000"))
        self.assertTrue(validate_pin_format("4829"))
        self.assertFalse(validate_pin_format("123"))
        self.assertFalse(validate_pin_format("12345"))
        self.assertFalse(validate_pin_format("12a4"))


if __name__ == "__main__":
    unittest.main()
