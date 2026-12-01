"""Interactive CLI for the Theory of Computation ATM PIN Verification DFA."""

from __future__ import annotations

import argparse
import json

from toc_atm import AtmPinDFA, validate_pin_format


def tokenize_command_sequence(raw: str) -> list[str]:
    """Parse space-separated tokens or compact strings like '1234 ENTER'."""
    tokens: list[str] = []
    for part in raw.strip().split():
        upper = part.upper()
        if upper in ("ENTER", "CLEAR", "CANCEL"):
            tokens.append(upper)
        else:
            tokens.extend(list(part))
    return tokens


def run_interactive(pin: str) -> None:
    dfa = AtmPinDFA(expected_pin=pin)
    state = dfa.initial_state
    step = 0

    print("\n=== ATM PIN Verification DFA Simulator ===")
    print("Formal Tuple:", json.dumps(dfa.formal_summary(), indent=2))
    print(f"Configured Secret PIN: {pin} (for testing/demo)")
    print("Commands: digits (0-9), ENTER, CLEAR, CANCEL, or 'quit'\n")

    while True:
        print(f"Current State: {state}")
        user_in = input("Input symbol(s) > ").strip()
        if user_in.lower() in ("quit", "exit"):
            break
        if not user_in:
            continue

        try:
            tokens = tokenize_command_sequence(user_in)
            for sym in tokens:
                step += 1
                next_state, output = dfa.transition(state, sym)
                print(f"  [Step {step}] delta({state}, {sym}) -> {next_state} | Output: {output}")
                state = next_state
        except ValueError as exc:
            print(f"  Error: {exc}")

        if state in ("ACCESS_GRANTED", "CARD_LOCKED", "SESSION_CANCELLED"):
            print(f"\nTerminal State Reached: {state} (Accepted={state in dfa.accepting_states})")
            again = input("Reset automaton to q0? [y/N]: ").strip().lower()
            if again == "y":
                state = dfa.initial_state
                step = 0
            else:
                break


def main() -> None:
    parser = argparse.ArgumentParser(description="ATM PIN Verification TOC DFA Simulator")
    parser.add_argument("--pin", default="1234", help="4-digit target PIN (default: 1234)")
    parser.add_argument("--sequence", type=str, help="Run non-interactive sequence, e.g. '9999 ENTER 1234 ENTER'")
    args = parser.parse_args()

    if not validate_pin_format(args.pin):
        raise SystemExit("Error: --pin must be exactly 4 digits (^[0-9]{4}$).")

    if args.sequence:
        dfa = AtmPinDFA(expected_pin=args.pin)
        tokens = tokenize_command_sequence(args.sequence)
        result = dfa.run(tokens)
        for tr in result.trace:
            print(f"[{tr.step_index}] delta({tr.current_state}, {tr.symbol}) -> {tr.next_state} | {tr.mealy_output}")
        print(f"\nFinal State: {result.final_state} | Status: {result.status} | Accepted: {result.accepted}")
    else:
        run_interactive(args.pin)


if __name__ == "__main__":
    main()
