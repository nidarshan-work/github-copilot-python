// Client-side rendering and interaction for the Flask-backed Sudoku.
const SIZE = 9;
const LEADERBOARD_KEY = 'sudoku-leaderboard-v1';

let puzzle = [];
let currentDifficulty = 'medium';
let elapsedSeconds = 0;
let timerStartedAt = null;
let timerInterval = null;
let hintsUsed = 0;
let gameCompleted = false;
let gameReady = false;
let checkInProgress = false;
let leaderboard = [];

function getInputs() {
  return document.querySelectorAll('#sudoku-board .sudoku-cell');
}

function getCurrentBoard() {
  const inputs = getInputs();
  return Array.from({length: SIZE}, (_, row) =>
    Array.from({length: SIZE}, (_, col) => {
      const value = inputs[row * SIZE + col].value;
      return value ? Number.parseInt(value, 10) : 0;
    })
  );
}

function setMessage(text, type = '') {
  const message = document.getElementById('message');
  message.className = type ? `message-${type}` : '';
  message.textContent = text;
}

function formatTime(seconds) {
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  return `${String(minutes).padStart(2, '0')}:${String(remainingSeconds).padStart(2, '0')}`;
}

function updateTimer() {
  if (timerStartedAt !== null) {
    elapsedSeconds = Math.floor((performance.now() - timerStartedAt) / 1000);
  }
  document.getElementById('timer').textContent = formatTime(elapsedSeconds);
}

function startTimer() {
  if (timerStartedAt !== null) return;
  timerStartedAt = performance.now() - elapsedSeconds * 1000;
  timerInterval = window.setInterval(updateTimer, 250);
  updateTimer();
}

function stopTimer() {
  if (timerInterval !== null) {
    window.clearInterval(timerInterval);
    timerInterval = null;
  }
  if (timerStartedAt !== null) {
    elapsedSeconds = Math.floor((performance.now() - timerStartedAt) / 1000);
    timerStartedAt = null;
  }
  updateTimer();
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || `Request failed (${response.status})`);
  }
  return data;
}

function createBoardElement() {
  const boardDiv = document.getElementById('sudoku-board');
  boardDiv.innerHTML = '';
  for (let row = 0; row < SIZE; row++) {
    const rowDiv = document.createElement('div');
    rowDiv.className = 'sudoku-row';
    for (let col = 0; col < SIZE; col++) {
      const input = document.createElement('input');
      input.type = 'text';
      input.maxLength = 1;
      input.className = 'sudoku-cell';
      input.dataset.row = row;
      input.dataset.col = col;
      input.inputMode = 'numeric';
      input.setAttribute('aria-label', `Row ${row + 1}, column ${col + 1}`);
      input.addEventListener('input', () => {
        input.value = input.value.replace(/[^1-9]/g, '');
        clearIncorrectHighlights();
        updateConflictHighlights();
        setMessage('');
        if (getCurrentBoard().every((values) => values.every(Boolean))) {
          void checkSolution();
        }
      });
      rowDiv.appendChild(input);
    }
    boardDiv.appendChild(rowDiv);
  }
}

function renderPuzzle(newPuzzle) {
  puzzle = newPuzzle;
  createBoardElement();
  const inputs = getInputs();
  for (let row = 0; row < SIZE; row++) {
    for (let col = 0; col < SIZE; col++) {
      const input = inputs[row * SIZE + col];
      const value = puzzle[row][col];
      const alternateBlock = (Math.floor(row / 3) + Math.floor(col / 3)) % 2 === 1;
      input.className = `sudoku-cell${alternateBlock ? ' block-alt' : ''}`;
      if (value !== 0) {
        input.value = value;
        input.disabled = true;
        input.classList.add('prefilled', 'locked');
      }
    }
  }
  updateConflictHighlights();
}

function clearIncorrectHighlights() {
  for (const input of getInputs()) input.classList.remove('incorrect');
}

function updateConflictHighlights() {
  const inputs = getInputs();
  for (const input of inputs) input.classList.remove('conflict');

  for (let first = 0; first < inputs.length; first++) {
    const firstCell = inputs[first];
    if (!firstCell.value) continue;
    const firstRow = Number(firstCell.dataset.row);
    const firstCol = Number(firstCell.dataset.col);
    for (let second = first + 1; second < inputs.length; second++) {
      const secondCell = inputs[second];
      if (firstCell.value !== secondCell.value) continue;
      const secondRow = Number(secondCell.dataset.row);
      const secondCol = Number(secondCell.dataset.col);
      const sameRow = firstRow === secondRow;
      const sameColumn = firstCol === secondCol;
      const sameBlock =
        Math.floor(firstRow / 3) === Math.floor(secondRow / 3) &&
        Math.floor(firstCol / 3) === Math.floor(secondCol / 3);
      if (sameRow || sameColumn || sameBlock) {
        firstCell.classList.add('conflict');
        secondCell.classList.add('conflict');
      }
    }
  }
}

function updateHintCount() {
  document.getElementById('hints-used').textContent = String(hintsUsed);
}

function resetGameState() {
  stopTimer();
  elapsedSeconds = 0;
  hintsUsed = 0;
  gameCompleted = false;
  checkInProgress = false;
  gameReady = false;
  updateHintCount();
  updateTimer();
  document.getElementById('completion-dialog').close();
}

async function newGame() {
  resetGameState();
  setMessage('');
  const difficulty = document.getElementById('difficulty').value;
  const newGameButton = document.getElementById('new-game');
  newGameButton.disabled = true;
  try {
    const data = await requestJson(`/new?difficulty=${encodeURIComponent(difficulty)}`);
    renderPuzzle(data.puzzle);
    currentDifficulty = data.difficulty || difficulty;
    gameReady = true;
    startTimer();
  } catch (error) {
    setMessage(`Unable to start a new game: ${error.message}`, 'error');
  } finally {
    newGameButton.disabled = false;
  }
}

async function checkSolution() {
  if (!gameReady || gameCompleted || checkInProgress) return;
  checkInProgress = true;
  const board = getCurrentBoard();
  try {
    const data = await requestJson('/check', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({board})
    });
    const inputs = getInputs();
    const incorrect = new Set(data.incorrect.map(([row, col]) => row * SIZE + col));
    let incorrectEntries = 0;
    for (let index = 0; index < inputs.length; index++) {
      const input = inputs[index];
      const isIncorrectEntry = incorrect.has(index) && Boolean(input.value);
      input.classList.toggle('incorrect', isIncorrectEntry);
      if (isIncorrectEntry) incorrectEntries++;
    }
    updateConflictHighlights();

    if (incorrectEntries > 0) {
      setMessage('Some entries are incorrect. Conflicting cells are highlighted.', 'error');
      return;
    }
    if (board.some((row) => row.includes(0))) {
      setMessage('No incorrect entries found. Keep going.');
      return;
    }

    const completion = await requestJson('/complete', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({board})
    });
    if (completion.complete) {
      completeGame();
    } else {
      setMessage('The board is not complete yet.');
    }
  } catch (error) {
    setMessage(`Unable to check the board: ${error.message}`, 'error');
  } finally {
    checkInProgress = false;
  }
}

async function requestHint() {
  if (!gameReady || gameCompleted) return;
  const hintButton = document.getElementById('hint');
  hintButton.disabled = true;
  try {
    const hint = await requestJson('/hint', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({board: getCurrentBoard()})
    });
    const index = hint.row * SIZE + hint.col;
    const cell = getInputs()[index];
    if (!cell || cell.disabled || cell.value) {
      throw new Error('The hinted cell is no longer empty. Please try again.');
    }
    cell.value = String(hint.value);
    cell.disabled = true;
    cell.classList.add('locked', 'hinted');
    hintsUsed++;
    updateHintCount();
    updateConflictHighlights();
    setMessage(`Hint filled row ${hint.row + 1}, column ${hint.col + 1}.`);
    if (getCurrentBoard().every((row) => row.every(Boolean))) {
      await checkSolution();
    }
  } catch (error) {
    setMessage(`Unable to get a hint: ${error.message}`, 'error');
  } finally {
    hintButton.disabled = false;
  }
}

function completeGame() {
  if (gameCompleted) return;
  gameCompleted = true;
  stopTimer();
  for (const input of getInputs()) {
    input.disabled = true;
    input.classList.add('locked');
  }
  document.getElementById('completion-time').textContent = formatTime(elapsedSeconds);
  document.getElementById('completion-hints').textContent = String(hintsUsed);
  document.getElementById('completion-dialog').showModal();
  document.getElementById('player-name').focus();
}

function isLeaderboardEntry(entry) {
  return (
    entry !== null &&
    typeof entry === 'object' &&
    typeof entry.name === 'string' &&
    entry.name.trim().length > 0 &&
    Number.isInteger(entry.timeSeconds) &&
    entry.timeSeconds >= 0 &&
    ['easy', 'medium', 'hard'].includes(entry.difficulty) &&
    Number.isInteger(entry.hints) &&
    entry.hints >= 0
  );
}

function sortLeaderboard(entries) {
  return entries
    .sort((a, b) =>
      a.timeSeconds - b.timeSeconds ||
      a.hints - b.hints ||
      a.name.localeCompare(b.name)
    )
    .slice(0, 10);
}

function loadLeaderboard() {
  const stored = localStorage.getItem(LEADERBOARD_KEY);
  if (stored === null) return [];
  let parsed;
  try {
    parsed = JSON.parse(stored);
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error;
    setMessage('Saved leaderboard data could not be read; new results can still be saved.', 'error');
    return [];
  }
  if (!Array.isArray(parsed)) {
    setMessage('Saved leaderboard data is invalid; new results can still be saved.', 'error');
    return [];
  }
  const validEntries = parsed.filter(isLeaderboardEntry);
  if (validEntries.length !== parsed.length) {
    setMessage('Some invalid saved leaderboard entries were ignored.', 'error');
  }
  return sortLeaderboard(validEntries);
}

function renderLeaderboard() {
  const tbody = document.getElementById('leaderboard-entries');
  const emptyMessage = document.getElementById('leaderboard-empty');
  tbody.replaceChildren();
  emptyMessage.hidden = leaderboard.length > 0;
  document.querySelector('.leaderboard-scroll').hidden = leaderboard.length === 0;

  leaderboard.forEach((entry, index) => {
    const row = document.createElement('tr');
    const values = [
      String(index + 1),
      entry.name,
      formatTime(entry.timeSeconds),
      `${entry.difficulty[0].toUpperCase()}${entry.difficulty.slice(1)}`,
      String(entry.hints)
    ];
    for (const value of values) {
      const cell = document.createElement('td');
      cell.textContent = value;
      row.appendChild(cell);
    }
    tbody.appendChild(row);
  });
}

function saveLeaderboardEntry(name) {
  const entry = {
    name,
    timeSeconds: elapsedSeconds,
    difficulty: currentDifficulty,
    hints: hintsUsed
  };
  const updatedLeaderboard = sortLeaderboard([...leaderboard, entry]);
  try {
    localStorage.setItem(LEADERBOARD_KEY, JSON.stringify(updatedLeaderboard));
  } catch (error) {
    setMessage(`Could not save the leaderboard: ${error.message}`, 'error');
    return false;
  }
  leaderboard = updatedLeaderboard;
  renderLeaderboard();
  return true;
}

function toggleTheme() {
  const root = document.documentElement;
  const useDarkTheme = root.dataset.theme !== 'dark';
  root.dataset.theme = useDarkTheme ? 'dark' : 'light';
  const toggle = document.getElementById('theme-toggle');
  toggle.setAttribute('aria-pressed', String(useDarkTheme));
  toggle.setAttribute(
    'aria-label',
    `Switch to ${useDarkTheme ? 'light' : 'dark'} mode`
  );
  toggle.textContent = `Use ${useDarkTheme ? 'light' : 'dark'} mode`;
}

window.addEventListener('load', () => {
  document.getElementById('new-game').addEventListener('click', newGame);
  document.getElementById('check-solution').addEventListener('click', checkSolution);
  document.getElementById('hint').addEventListener('click', requestHint);
  document.getElementById('difficulty').addEventListener('change', newGame);
  document.getElementById('theme-toggle').addEventListener('click', toggleTheme);
  document.getElementById('skip-save').addEventListener('click', () => {
    document.getElementById('completion-dialog').close();
    setMessage(`Puzzle solved in ${formatTime(elapsedSeconds)}.`);
  });
  document.getElementById('completion-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const nameInput = document.getElementById('player-name');
    const name = nameInput.value.trim();
    if (!name) {
      nameInput.setCustomValidity('Enter a name to save your time.');
      nameInput.reportValidity();
      return;
    }
    nameInput.setCustomValidity('');
    if (saveLeaderboardEntry(name.slice(0, 24))) {
      document.getElementById('completion-dialog').close();
      setMessage('Your time was added to the leaderboard.', 'success');
    }
  });
  document.getElementById('player-name').addEventListener('input', (event) => {
    event.currentTarget.setCustomValidity('');
  });

  leaderboard = loadLeaderboard();
  renderLeaderboard();
  newGame();
});
