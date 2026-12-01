"""Formal Theory of Computation (TOC) model for ATM PIN verification.

Models ATM PIN verification as a Deterministic Finite Automaton (DFA) with
Mealy outputs: M = (Q, Sigma, delta, q0, F, Lambda, lambda_fn).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

DIGITS = tuple("0123456789")
CONTROL_SYMBOLS = ("ENTER", "CLEAR", "CANCEL")
ALPHABET = DIGITS + CONTROL_SYMBOLS

PIN_PHASES = ("q0", "q1", "q2", "q3", "q4", "e1", "e2", "e3", "e4", "q_over")
TERMINAL_STATES = ("ACCESS_GRANTED", "CARD_LOCKED", "SESSION_CANCELLED")
PIN_FORMAT_REGEX = re.compile(r"^[0-9]{4}$")


@dataclass(frozen=True)
class TransitionStep:
    """Represents a single deterministic transition delta(state, symbol) -> next_state."""

    step_index: int
    current_state: str
    symbol: str
    next_state: str
    mealy_output: str


@dataclass(frozen=True)
class SimulationResult:
    """Final result of running an input sequence through the ATM DFA."""

    accepted: bool
    final_state: str
    status: str
    trace: list[TransitionStep]


def validate_pin_format(pin: str) -> bool:
    """Check whether a PIN belongs to the regular language L = [0-9]{4}."""
    return bool(PIN_FORMAT_REGEX.fullmatch(pin))


class AtmPinDFA:
    """Explicit 5-tuple DFA + Mealy machine for 4-digit ATM PIN verification (max 3 attempts)."""

    def __init__(self, expected_pin: str = "1234", max_attempts: int = 3) -> None:
        if not validate_pin_format(expected_pin):
            raise ValueError("expected_pin must match regular expression ^[0-9]{4}$")
        if max_attempts < 1:
            raise ValueError("max_attempts must be >= 1")

        self.expected_pin = expected_pin
        self.max_attempts = max_attempts

        # Q: finite set of states
        self.states: tuple[str, ...] = tuple(
            f"A{attempt}_{phase}"
            for attempt in range(1, max_attempts + 1)
            for phase in PIN_PHASES
        ) + TERMINAL_STATES

        # Sigma: finite input alphabet
        self.alphabet: tuple[str, ...] = ALPHABET

        # q0: initial state
        self.initial_state: str = "A1_q0"

        # F: set of accepting states
        self.accepting_states: frozenset[str] = frozenset({"ACCESS_GRANTED"})

        # Precompute total deterministic transition table delta(q, a) and Mealy output lambda(q, a)
        self._delta: dict[tuple[str, str], tuple[str, str]] = self._build_transition_table()

    def _build_transition_table(self) -> dict[tuple[str, str], tuple[str, str]]:
        table: dict[tuple[str, str], tuple[str, str]] = {}

        # Terminal states are absorbing (self-loops) to keep delta total
        for term in TERMINAL_STATES:
            for sym in self.alphabet:
                msg = (
                    "Session already accepted"
                    if term == "ACCESS_GRANTED"
                    else "Card locked - visit branch"
                    if term == "CARD_LOCKED"
                    else "Session cancelled"
                )
                table[(term, sym)] = (term, msg)

        for attempt in range(1, self.max_attempts + 1):
            for phase in PIN_PHASES:
                state = f"A{attempt}_{phase}"

                # Digit transitions
                for digit in DIGITS:
                    if phase in ("q0", "q1", "q2", "q3"):
                        idx = int(phase[1])
                        if digit == self.expected_pin[idx]:
                            next_phase = f"q{idx + 1}"
                        else:
                            next_phase = f"e{idx + 1}"
                        table[(state, digit)] = (f"A{attempt}_{next_phase}", "Mask *")
                    elif phase in ("e1", "e2", "e3"):
                        idx = int(phase[1])
                        table[(state, digit)] = (f"A{attempt}_e{idx + 1}", "Mask *")
                    else:
                        # q4 or e4 or q_over -> entering a 5th+ digit goes to overflow trap
                        table[(state, digit)] = (f"A{attempt}_q_over", "Mask * (Max 4 digits)")

                # CLEAR resets current attempt's PIN buffer back to q0
                table[(state, "CLEAR")] = (f"A{attempt}_q0", f"Cleared (Attempt {attempt}/{self.max_attempts})")

                # CANCEL terminates session immediately
                table[(state, "CANCEL")] = ("SESSION_CANCELLED", "Session cancelled by user")

                # ENTER checks if the DFA is in exact-match q4
                if phase == "q4":
                    table[(state, "ENTER")] = ("ACCESS_GRANTED", "PIN Verified - Access Granted")
                else:
                    if attempt < self.max_attempts:
                        next_attempt = attempt + 1
                        table[(state, "ENTER")] = (
                            f"A{next_attempt}_q0",
                            f"Invalid PIN - Retry ({next_attempt}/{self.max_attempts})",
                        )
                    else:
                        table[(state, "ENTER")] = (
                            "CARD_LOCKED",
                            "3 Failed Attempts - Card Locked",
                        )

        return table

    def transition(self, state: str, symbol: str) -> tuple[str, str]:
        """Compute delta(state, symbol) -> (next_state, mealy_output)."""
        if state not in self.states:
            raise ValueError(f"Unknown state: {state}")
        if symbol not in self.alphabet:
            raise ValueError(f"Symbol '{symbol}' not in alphabet Sigma = {self.alphabet}")
        return self._delta[(state, symbol)]

    def run(self, symbols: Iterable[str]) -> SimulationResult:
        """Execute a sequence of symbols from q0 and return acceptance + full trace."""
        state = self.initial_state
        trace: list[TransitionStep] = []

        for idx, sym in enumerate(symbols, start=1):
            next_state, output = self.transition(state, sym)
            trace.append(
                TransitionStep(
                    step_index=idx,
                    current_state=state,
                    symbol=sym,
                    next_state=next_state,
                    mealy_output=output,
                )
            )
            state = next_state

        accepted = state in self.accepting_states
        if accepted:
            status = "ACCEPTED"
        elif state == "CARD_LOCKED":
            status = "LOCKED"
        elif state == "SESSION_CANCELLED":
            status = "CANCELLED"
        else:
            status = "IN_PROGRESS"

        return SimulationResult(
            accepted=accepted,
            final_state=state,
            status=status,
            trace=trace,
        )

    def verify_pin_string(self, pin_attempt: str) -> SimulationResult:
        """Convenience helper: run digit characters of a single attempt followed by ENTER."""
        tokens = list(pin_attempt) + ["ENTER"]
        return self.run(tokens)

    def formal_summary(self) -> dict[str, object]:
        """Return formal 5-tuple metadata for inspection."""
        return {
            "total_states_Q": len(self.states),
            "alphabet_Sigma": list(self.alphabet),
            "initial_state_q0": self.initial_state,
            "accepting_states_F": sorted(self.accepting_states),
            "pin_regex": PIN_FORMAT_REGEX.pattern,
            "chomsky_class": "Type-3 (Regular Language / Deterministic Finite Automaton)",
        }
