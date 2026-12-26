/**
 * Shows the state file written by the application, and keeps it up to date.
 */

const STATE_FILE = "scoreboard_state.json";
const UPDATE_INTERVAL = 500;
const DEFAULT_STYLE = "classic";
const TEAMS = ["local", "visitor"];

// Shown until the application writes the file for the first time.
const INITIAL_STATE = {
  local: { name: "LOCAL", color: "#E53935", sets: [0, 0, 0] },
  visitor: { name: "VISITOR", color: "#1E88E5", sets: [0, 0, 0] },
  style: DEFAULT_STYLE,
  current_set: 1,
};

// Shown by preview.html, with index.html?preview=<style>.
const SAMPLE_STATE = {
  local: { name: "Team 1", color: "#E53935", sets: [15, 11, 0] },
  visitor: { name: "Team 2", color: "#1E88E5", sets: [12, 9, 0] },
  current_set: 2,
};

/* ===============================
   STATE FILE
================================ */

function isValidTeam(team) {
  return Array.isArray(team?.sets) && /^#[0-9a-f]{6}$/i.test(team.color);
}

/** Return the state, or null if the file is missing, damaged or incomplete. */
async function loadState() {
  try {
    const response = await fetch(`${STATE_FILE}?t=${Date.now()}`);
    if (!response.ok) {
      throw new Error(`HTTP status ${response.status}`);
    }
    const state = await response.json();
    if (!TEAMS.every((team) => isValidTeam(state?.[team]))) {
      throw new Error("The state is not complete");
    }
    return state;
  } catch (error) {
    console.error("Could not load the state:", error);
    return null;
  }
}

/* ===============================
   COLORS
================================ */

/** Return the WCAG relative luminance of a #RRGGBB color, from 0 to 1. */
function luminance(color) {
  const [red, green, blue] = [1, 3, 5].map((start) => {
    const channel = parseInt(color.slice(start, start + 2), 16) / 255;
    return channel <= 0.04045
      ? channel / 12.92
      : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

/** Same rule as readable_text_color() in theme/dynamic_colors.py. */
function readableTextColor(background) {
  return 1.05 / (luminance(background) + 0.05) >= 3 ? "#FFFFFF" : "#000000";
}

/* ===============================
   DESIGN
================================ */

let requestedStyle = null;

/**
 * Load styles/<style>.css. An unknown style uses the default design.
 * Return whether the design changes.
 */
function applyStyle(style) {
  const isName = typeof style === "string" && /^[a-z0-9-]+$/i.test(style);
  const name = isName ? style : DEFAULT_STYLE;
  if (name === requestedStyle) {
    return false;
  }
  requestedStyle = name;
  loadDesign(name, name);
  return true;
}

/** Replace the design once the new one is ready, so it never shows without. */
function loadDesign(name, requestedAs) {
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = `styles/${name}.css`;
  link.onload = () => {
    if (requestedAs !== requestedStyle) {
      link.remove(); // Another design was chosen while this one was loading.
      return;
    }
    document.querySelectorAll("link.design").forEach((old) => old.remove());
    link.className = "design";
  };
  link.onerror = () => {
    link.remove();
    if (name !== DEFAULT_STYLE && requestedAs === requestedStyle) {
      console.error(`Unknown style "${name}", using "${DEFAULT_STYLE}"`);
      loadDesign(DEFAULT_STYLE, requestedAs);
    }
  };
  document.head.append(link);
}

/* ===============================
   SCOREBOARD
================================ */

/** Leave a row with this number of cells after its name, and return them. */
function getCells(row, className, count) {
  const cells = [...row.querySelectorAll(`.${className}`)];
  while (cells.length > count) {
    cells.pop().remove();
  }
  while (cells.length < count) {
    const cell = document.createElement("div");
    cell.className = className;
    row.append(cell);
    cells.push(cell);
  }
  return cells;
}

/** Without this, a point still marked would be animated when shown again. */
function stopAnimations() {
  document
    .querySelectorAll(".score-updated")
    .forEach((cell) => cell.classList.remove("score-updated"));
}

function updateScore(cell, points, animate) {
  const text = String(points);
  if (cell.textContent === text) {
    return;
  }
  const isNew = cell.textContent === "";
  cell.textContent = text;
  // Some designs hide sets, and a hidden cell never ends its animation.
  const isVisible = cell.getClientRects().length > 0;
  if (animate && !isNew && isVisible) {
    cell.classList.remove("score-updated");
    void cell.offsetWidth; // Restarts the animation if it was still running.
    cell.classList.add("score-updated");
  }
}

function markCurrent(cells, currentSet) {
  cells.forEach((cell, index) =>
    cell.classList.toggle("current", index + 1 === currentSet)
  );
}

let shownSet = null;

function render(state, animate) {
  const root = document.documentElement;
  const setCount = state.local.sets.length;
  const currentSet = state.current_set ?? 1;

  const designChanges = applyStyle(state.style);
  if (designChanges || currentSet !== shownSet) {
    stopAnimations();
    shownSet = currentSet;
  }
  // The old design and the new one would both animate the same point.
  const animateScores = animate && !designChanges;
  root.style.setProperty("--sets", setCount);

  const setNumbers = getCells(document.querySelector(".header"), "set", setCount);
  setNumbers.forEach((cell, index) => (cell.textContent = index + 1));
  markCurrent(setNumbers, currentSet);

  for (const team of TEAMS) {
    const { name, color, sets } = state[team];
    root.style.setProperty(`--${team}-color`, color);
    root.style.setProperty(`--${team}-text`, readableTextColor(color));

    const row = document.querySelector(`.team.${team}`);
    row.querySelector(".name").textContent = name;
    const scores = getCells(row, "score", setCount);
    markCurrent(scores, currentSet); // First: it decides which cells are hidden.
    scores.forEach((cell, index) =>
      updateScore(cell, sets[index], animateScores)
    );
  }
}

/* ===============================
   UPDATE LOOP
================================ */

let previousState = null;

async function update() {
  const state = await loadState();
  const text = JSON.stringify(state);
  if (state && text !== previousState) {
    // The first state is not a change in the match: do not animate it.
    render(state, previousState !== null);
    previousState = text;
  }
  setTimeout(update, UPDATE_INTERVAL);
}

document.addEventListener("animationend", (event) =>
  event.target.classList.remove("score-updated")
);

const previewStyle = new URLSearchParams(location.search).get("preview");
if (previewStyle) {
  render({ ...SAMPLE_STATE, style: previewStyle }, false);
} else {
  render(INITIAL_STATE, false);
  update();
}
