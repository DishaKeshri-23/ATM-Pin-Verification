# ATM PIN Verification Model (Theory of Computation)

A Theory of Computation (TOC) implementation modeling **ATM PIN Verification** as a **Deterministic Finite Automaton (DFA) with Mealy outputs**, including both:
1. A **Visual Interactive Web Simulator** (`index.html`, `styles.css`, `atm_toc.js`) with a live SVG state-transition diagram and ATM keypad.
2. A **Formal Python DFA Engine & CLI Simulator** (`toc_atm.py`, `main.py`) with unit tests (`tests/test_toc_atm.py`).

## Formal Automaton Specification

$$M = (Q, \Sigma, \delta, q_0, F)$$

- **States ($Q$, 33 total):**
  - 30 active states `A{1,2,3}_{q0,q1,q2,q3,q4,e1,e2,e3,e4,q_over}` (attempt counter $\times$ PIN match/mismatch phase)
  - 3 terminal states: `ACCESS_GRANTED`, `CARD_LOCKED`, `SESSION_CANCELLED`
- **Alphabet ($\Sigma$, 13 symbols):** `{0, 1, 2, 3, 4, 5, 6, 7, 8, 9, ENTER, CLEAR, CANCEL}`
- **Initial State ($q_0$):** `A1_q0`
- **Accepting States ($F$):** `{ACCESS_GRANTED}`
- **Chomsky Classification:** **Type-3 (Regular Language)** — because PIN length (`4`) and retry count (`3`) are bounded, finite memory suffices (no PDA stack or TM tape required).
- **Security Masking Property:** Mismatch states `e1..e4` mirror `q1..q4` length-for-length so wrong digits are still masked until `ENTER` is pressed.

## Open & Run in VS Code

Open `D:\Projects\atm-pin-toc-model` in VS Code (`File -> Open Folder...`):

### 1. Visual Web Simulator
- Right-click `index.html` -> **Open with Live Server**, **or**
- Run in VS Code Terminal:
  ```powershell
  python -m http.server 5501 --bind 127.0.0.1
  ```
  Then open **http://127.0.0.1:5501** in your browser (or double-click `index.html`).

### 2. Python CLI & Unit Tests
```powershell
# Interactive CLI simulator
python main.py --pin 1234

# Non-interactive sequence trace
python main.py --pin 1234 --sequence "9999 ENTER 1234 ENTER"

# Run unit tests
python -m unittest discover -s tests -v
```
