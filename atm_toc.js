(function () {
  "use strict";

  const DIGITS = "0123456789";
  const PIN_REGEX = /^[0-9]{4}$/;
  const MAX_ATTEMPTS = 3;

  let expectedPin = "1234";
  let currentState = "A1_q0";
  let typedBuffer = "";
  let trace = [];
  let demoTimer = null;

  const attemptBadge = document.getElementById("attemptBadge");
  const stateBadge = document.getElementById("stateBadge");
  const screenMsg = document.getElementById("screenMsg");
  const pinDots = document.getElementById("pinDots");
  const mealyOutput = document.getElementById("mealyOutput");
  const atmScreen = document.getElementById("atmScreen");
  const traceList = document.getElementById("traceList");
  const traceCount = document.getElementById("traceCount");
  const secretPinInput = document.getElementById("secretPinInput");
  const pinConfigError = document.getElementById("pinConfigError");

  function parseState(state) {
    if (state === "ACCESS_GRANTED" || state === "CARD_LOCKED" || state === "SESSION_CANCELLED") {
      return { attempt: null, phase: state, terminal: true };
    }
    const [attPart, ...rest] = state.split("_");
    return { attempt: Number(attPart.slice(1)), phase: rest.join("_"), terminal: false };
  }

  function transition(state, symbol) {
    const info = parseState(state);
    if (info.terminal) {
      const msg =
        state === "ACCESS_GRANTED"
          ? "Session already accepted"
          : state === "CARD_LOCKED"
          ? "Card locked - visit branch"
          : "Session cancelled";
      return { nextState: state, output: msg, edgeId: null };
    }

    const { attempt, phase } = info;

    if (DIGITS.includes(symbol)) {
      if (["q0", "q1", "q2", "q3"].includes(phase)) {
        const idx = Number(phase[1]);
        const match = symbol === expectedPin[idx];
        const nextPhase = match ? `q${idx + 1}` : `e${idx + 1}`;
        return {
          nextState: `A${attempt}_${nextPhase}`,
          output: "Mask *",
          edgeId: `edge-${phase}-${nextPhase}`,
        };
      }
      if (["e1", "e2", "e3"].includes(phase)) {
        const idx = Number(phase[1]);
        const nextPhase = `e${idx + 1}`;
        return {
          nextState: `A${attempt}_${nextPhase}`,
          output: "Mask *",
          edgeId: `edge-${phase}-${nextPhase}`,
        };
      }
      return {
        nextState: `A${attempt}_q_over`,
        output: "Mask * (Max 4 digits)",
        edgeId: phase === "q4" ? "edge-q4-over" : phase === "e4" ? "edge-e4-over" : null,
      };
    }

    if (symbol === "CLEAR") {
      return {
        nextState: `A${attempt}_q0`,
        output: `Cleared (Attempt ${attempt}/${MAX_ATTEMPTS})`,
        edgeId: null,
      };
    }

    if (symbol === "CANCEL") {
      return {
        nextState: "SESSION_CANCELLED",
        output: "Session cancelled by user",
        edgeId: null,
      };
    }

    if (symbol === "ENTER") {
      if (phase === "q4") {
        return {
          nextState: "ACCESS_GRANTED",
          output: "PIN Verified - Access Granted",
          edgeId: "edge-q4-acc",
        };
      }
      if (attempt < MAX_ATTEMPTS) {
        const nextAttempt = attempt + 1;
        return {
          nextState: `A${nextAttempt}_q0`,
          output: `Invalid PIN - Retry (${nextAttempt}/${MAX_ATTEMPTS})`,
          edgeId: "edge-retry-q0",
        };
      }
      return {
        nextState: "CARD_LOCKED",
        output: "3 Failed Attempts - Card Locked",
        edgeId: "edge-fail-lock",
      };
    }

    throw new Error(`Invalid symbol: ${symbol}`);
  }

  function updateDiagramLabels() {
    for (let i = 0; i < 4; i++) {
      document.getElementById(`lbl-d${i}`).textContent = expectedPin[i];
      document.getElementById(`lbl-nd${i}`).textContent = `≠${expectedPin[i]}`;
    }
  }

  function highlightDiagram(state, edgeId) {
    document.querySelectorAll(".node").forEach((el) => el.classList.remove("active-node"));
    document.querySelectorAll(".edge").forEach((el) => {
      el.classList.remove("active-edge");
      el.setAttribute("marker-end", "url(#arrow)");
    });

    const info = parseState(state);
    if (info.terminal) {
      const node = document.querySelector(`.node[data-terminal="${state}"]`);
      if (node) node.classList.add("active-node");
    } else {
      const node = document.querySelector(`.node[data-phase="${info.phase}"]`);
      if (node) node.classList.add("active-node");
    }

    if (edgeId) {
      const edge = document.getElementById(edgeId);
      if (edge) {
        edge.classList.add("active-edge");
        edge.setAttribute("marker-end", "url(#arrow-active)");
      }
    }
  }

  function renderUI(lastOutput = "Ready", lastEdgeId = null) {
    const info = parseState(currentState);
    stateBadge.textContent = `State: ${currentState}`;

    atmScreen.classList.remove("accepted", "locked");
    if (currentState === "ACCESS_GRANTED") {
      atmScreen.classList.add("accepted");
      attemptBadge.textContent = "ACCEPTED (F)";
      screenMsg.textContent = "Access Granted — Welcome!";
    } else if (currentState === "CARD_LOCKED") {
      atmScreen.classList.add("locked");
      attemptBadge.textContent = "LOCKED (Trap)";
      screenMsg.textContent = "Card Locked after 3 failed attempts";
    } else if (currentState === "SESSION_CANCELLED") {
      atmScreen.classList.add("locked");
      attemptBadge.textContent = "CANCELLED";
      screenMsg.textContent = "Session Cancelled — Card Ejected";
    } else {
      attemptBadge.textContent = `Attempt ${info.attempt} / ${MAX_ATTEMPTS}`;
      screenMsg.textContent = "Enter 4-digit PIN and press ENTER";
    }

    const slots = ["_", "_", "_", "_"];
    for (let i = 0; i < Math.min(typedBuffer.length, 4); i++) {
      slots[i] = "*";
    }
    pinDots.textContent = typedBuffer.length > 4 ? `* * * * (+${typedBuffer.length - 4})` : slots.join(" ");
    mealyOutput.textContent = `Mealy output λ(q, a): ${lastOutput}`;

    highlightDiagram(currentState, lastEdgeId);

    traceCount.textContent = `${trace.length} step${trace.length === 1 ? "" : "s"}`;
    if (trace.length === 0) {
      traceList.innerHTML = `<p class="muted">Press keypad buttons or run a demo scenario to observe &delta;(q, a) transitions.</p>`;
    } else {
      traceList.innerHTML = trace
        .slice()
        .reverse()
        .map(
          (t) => `
          <div class="trace-row">
            <span>#${t.step} &delta;(${t.from}, <strong>${t.symbol}</strong>) &rarr; ${t.to}</span>
            <span class="muted">${t.output}</span>
          </div>`
        )
        .join("");
    }
  }

  function stepSymbol(symbol) {
    const prevState = currentState;
    const { nextState, output, edgeId } = transition(currentState, symbol);

    if (!parseState(prevState).terminal) {
      if (DIGITS.includes(symbol)) {
        typedBuffer += symbol;
      } else if (symbol === "CLEAR" || symbol === "ENTER" || symbol === "CANCEL") {
        typedBuffer = "";
      }
    }

    currentState = nextState;
    trace.push({
      step: trace.length + 1,
      from: prevState,
      symbol,
      to: nextState,
      output,
    });

    renderUI(output, edgeId);
  }

  function resetAutomaton() {
    if (demoTimer) {
      clearInterval(demoTimer);
      demoTimer = null;
    }
    currentState = "A1_q0";
    typedBuffer = "";
    trace = [];
    renderUI("Ready", null);
  }

  function runDemoSequence(symbols) {
    resetAutomaton();
    let idx = 0;
    demoTimer = setInterval(() => {
      if (idx >= symbols.length) {
        clearInterval(demoTimer);
        demoTimer = null;
        return;
      }
      stepSymbol(symbols[idx]);
      idx++;
    }, 450);
  }

  document.querySelectorAll("[data-sym]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (demoTimer) {
        clearInterval(demoTimer);
        demoTimer = null;
      }
      stepSymbol(btn.dataset.sym);
    });
  });

  document.getElementById("resetBtn").addEventListener("click", resetAutomaton);

  document.getElementById("applyPinBtn").addEventListener("click", () => {
    const candidate = secretPinInput.value.trim();
    if (!PIN_REGEX.test(candidate)) {
      pinConfigError.textContent = "PIN must be exactly 4 digits (0-9).";
      return;
    }
    pinConfigError.textContent = "";
    expectedPin = candidate;
    updateDiagramLabels();
    resetAutomaton();
  });

  document.getElementById("demoValid").addEventListener("click", () => {
    runDemoSequence([...expectedPin.split(""), "ENTER"]);
  });

  document.getElementById("demoRetry").addEventListener("click", () => {
    const wrongDigit = expectedPin[0] === "9" ? "0" : "9";
    runDemoSequence([wrongDigit, "0", "0", "0", "ENTER", ...expectedPin.split(""), "ENTER"]);
  });

  document.getElementById("demoLock").addEventListener("click", () => {
    const wrongDigit = expectedPin[0] === "9" ? "0" : "9";
    const bad = [wrongDigit, "0", "0", "0", "ENTER"];
    runDemoSequence([...bad, ...bad, ...bad]);
  });

  document.getElementById("demoClear").addEventListener("click", () => {
    const wrongDigit = expectedPin[0] === "9" ? "0" : "9";
    runDemoSequence([wrongDigit, "8", "CLEAR", ...expectedPin.split(""), "ENTER"]);
  });

  document.getElementById("demoOverflow").addEventListener("click", () => {
    runDemoSequence([...expectedPin.split(""), "5", "ENTER"]);
  });

  updateDiagramLabels();
  renderUI("Ready", null);
})();
