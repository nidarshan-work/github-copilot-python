"""Flask routes for the Sudoku game."""

from __future__ import annotations

from typing import TypedDict

from flask import Flask, Response, jsonify, render_template, request

import sudoku_logic

app = Flask(__name__)

class CurrentGame(TypedDict):
    """In-memory state for the single active Sudoku game."""

    puzzle: sudoku_logic.Board | None
    locked: sudoku_logic.LockedMask | None
    board: sudoku_logic.Board | None
    solution: sudoku_logic.Board | None
    difficulty: str | None


CURRENT: CurrentGame = {
    "puzzle": None,
    "locked": None,
    "board": None,
    "solution": None,
    "difficulty": None,
}


def _error(message: str, status: int) -> tuple[Response, int]:
    """Build the standard JSON error response."""
    return jsonify({"error": message}), status


def _request_board(data: object) -> sudoku_logic.Board:
    """Read and validate a board supplied in a JSON object."""
    if not isinstance(data, dict) or "board" not in data:
        raise ValueError("Request must include a board")
    return sudoku_logic.validate_board(data["board"])


@app.errorhandler(404)
def handle_not_found(error: Exception) -> tuple[Response, int]:
    """Return JSON for unknown routes and unavailable hint resources."""
    return _error("Not found", 404)


@app.errorhandler(500)
def handle_internal_error(error: Exception) -> tuple[Response, int]:
    """Keep unexpected server errors in the same JSON response shape."""
    return _error("Internal server error", 500)


@app.route("/")
def index() -> str:
    """Render the Sudoku game page."""
    return render_template("index.html")


@app.route("/new")
def new_game() -> Response | tuple[Response, int]:
    """Create a puzzle for a named difficulty or an explicit clue count."""
    difficulty = request.args.get("difficulty", "medium").lower()
    if difficulty not in sudoku_logic.DIFFICULTY_CLUES:
        return _error("Difficulty must be Easy, Medium, or Hard", 400)
    clue_parameter = request.args.get("clues")
    if clue_parameter is None:
        clues = sudoku_logic.DIFFICULTY_CLUES[difficulty]
    else:
        try:
            clues = int(clue_parameter)
        except ValueError:
            return _error("Clues must be an integer from 17 to 81", 400)

    try:
        puzzle, locked, solution = sudoku_logic.generate_puzzle(clues)
    except ValueError as error:
        return _error(str(error), 400)

    CURRENT.update(
        puzzle=puzzle,
        locked=locked,
        board=sudoku_logic.deep_copy(puzzle),
        solution=solution,
        difficulty=difficulty,
    )
    return jsonify(
        {
            "puzzle": puzzle,
            "locked": locked,
            "difficulty": difficulty,
        }
    )


@app.route("/check", methods=["POST"])
def check_solution() -> Response | tuple[Response, int]:
    """Return coordinates that do not match the active solution."""
    solution = CURRENT.get("solution")
    if solution is None:
        return _error("No game in progress", 400)
    try:
        board = _request_board(request.get_json(silent=True))
    except ValueError as error:
        return _error(str(error), 400)
    incorrect = [
        [row, col]
        for row in range(sudoku_logic.SIZE)
        for col in range(sudoku_logic.SIZE)
        if board[row][col] != solution[row][col]
    ]
    return jsonify({"incorrect": incorrect})


@app.route("/edit", methods=["POST"])
def edit_cell() -> Response | tuple[Response, int]:
    """Validate and apply one cell edit to the active board."""
    board = CURRENT.get("board")
    locked = CURRENT.get("locked")
    if board is None or locked is None:
        return _error("No game in progress", 400)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error("Request must be a JSON object", 400)
    try:
        row, col, value = data.get("row"), data.get("col"), data.get("value")
        sudoku_logic.validate_cell_edit(board, locked, row, col, value)
    except ValueError as error:
        return _error(str(error), 400)
    board[row][col] = value
    return jsonify({"board": board})


@app.route("/hint", methods=["POST"])
def get_hint() -> Response | tuple[Response, int]:
    """Return the next safe empty cell and its solution value."""
    solution = CURRENT.get("solution")
    current_board = CURRENT.get("board")
    if solution is None or current_board is None:
        return _error("No game in progress", 400)
    data = request.get_json(silent=True)
    try:
        board = _request_board(data) if data is not None else current_board
        hint = sudoku_logic.next_hint(board, solution)
    except ValueError as error:
        return _error(str(error), 400)
    if hint is None:
        return _error("No valid empty cell is available for a hint", 404)
    row, col, value = hint
    return jsonify({"row": row, "col": col, "value": value})


@app.route("/complete", methods=["POST"])
def check_completion() -> Response | tuple[Response, int]:
    """Return whether the submitted board matches the active solution."""
    solution = CURRENT.get("solution")
    if solution is None:
        return _error("No game in progress", 400)
    try:
        board = _request_board(request.get_json(silent=True))
        complete = sudoku_logic.is_complete(board, solution)
    except ValueError as error:
        return _error(str(error), 400)
    return jsonify({"complete": complete})


if __name__ == "__main__":
    app.run(debug=True)
