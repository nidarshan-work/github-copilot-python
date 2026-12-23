from __future__ import annotations

import random
from typing import TypeAlias

SIZE = 9
BOX_SIZE = 3
EMPTY = 0

Board: TypeAlias = list[list[int]]
LockedMask: TypeAlias = list[list[bool]]

DIFFICULTY_CLUES = {"easy": 40, "medium": 32, "hard": 26}
MINIMUM_UNIQUE_CLUES = 17


def deep_copy(board: Board) -> Board:
    """Return a row-by-row copy of a Sudoku board."""
    return [row.copy() for row in board]


def create_empty_board() -> Board:
    """Create a 9-by-9 empty Sudoku board."""
    return [[EMPTY for _ in range(SIZE)] for _ in range(SIZE)]


def validate_board(board: object) -> Board:
    """Validate the board shape and cell values, then return it as a Board."""
    if not isinstance(board, list) or len(board) != SIZE:
        raise ValueError("Board must contain exactly 9 rows")
    for row in board:
        if not isinstance(row, list) or len(row) != SIZE:
            raise ValueError("Each board row must contain exactly 9 cells")
        if any(type(value) is not int or value < EMPTY or value > SIZE for value in row):
            raise ValueError("Board cells must be integers from 0 to 9")
    return board


def _valid_coordinate(row: int, col: int) -> bool:
    return (
        type(row) is int
        and type(col) is int
        and 0 <= row < SIZE
        and 0 <= col < SIZE
    )


def is_safe(board: Board, row: int, col: int, number: int) -> bool:
    """Return whether ``number`` can be placed at the given cell."""
    validate_board(board)
    if not _valid_coordinate(row, col):
        raise ValueError("Row and column must be between 0 and 8")
    if type(number) is not int or not 1 <= number <= SIZE:
        raise ValueError("Number must be an integer from 1 to 9")

    box_row = row - row % BOX_SIZE
    box_col = col - col % BOX_SIZE
    for index in range(SIZE):
        if index != col and board[row][index] == number:
            return False
        if index != row and board[index][col] == number:
            return False
    for box_r in range(box_row, box_row + BOX_SIZE):
        for box_c in range(box_col, box_col + BOX_SIZE):
            if (box_r, box_c) != (row, col) and board[box_r][box_c] == number:
                return False
    return True


def _candidates(board: Board, row: int, col: int) -> set[int]:
    used = set(board[row])
    used.update(board[index][col] for index in range(SIZE))
    box_row = row - row % BOX_SIZE
    box_col = col - col % BOX_SIZE
    used.update(
        board[r][c]
        for r in range(box_row, box_row + BOX_SIZE)
        for c in range(box_col, box_col + BOX_SIZE)
    )
    return set(range(1, SIZE + 1)) - used


def _find_next_cell(board: Board) -> tuple[int, int, set[int]] | None:
    """Choose an empty cell with the fewest candidates (MRV heuristic)."""
    best: tuple[int, int, set[int]] | None = None
    for row in range(SIZE):
        for col in range(SIZE):
            if board[row][col] == EMPTY:
                candidates = _candidates(board, row, col)
                if not candidates:
                    return row, col, candidates
                if best is None or len(candidates) < len(best[2]):
                    best = row, col, candidates
                    if len(candidates) == 1:
                        return best
    return best


def _has_valid_givens(board: Board) -> bool:
    """Return whether all non-empty givens obey Sudoku constraints."""
    for row in range(SIZE):
        for col in range(SIZE):
            value = board[row][col]
            if value != EMPTY:
                board[row][col] = EMPTY
                safe = is_safe(board, row, col, value)
                board[row][col] = value
                if not safe:
                    return False
    return True


def solve_board(board: Board) -> Board | None:
    """Return one solution without modifying the input, or ``None`` if unsolvable."""
    validate_board(board)
    working = deep_copy(board)
    if not _has_valid_givens(working):
        return None

    def solve() -> bool:
        next_cell = _find_next_cell(working)
        if next_cell is None:
            return True
        row, col, candidates = next_cell
        for candidate in sorted(candidates):
            working[row][col] = candidate
            if solve():
                return True
            working[row][col] = EMPTY
        working[row][col] = EMPTY
        return False

    return working if solve() else None


def count_solutions(board: Board) -> int:
    """Return 0, 1, or 2 (meaning multiple), stopping after the second solution."""
    validate_board(board)
    working = deep_copy(board)
    if not _has_valid_givens(working):
        return 0

    count = 0

    def search() -> None:
        nonlocal count
        if count > 1:
            return
        next_cell = _find_next_cell(working)
        if next_cell is None:
            count += 1
            return
        row, col, candidates = next_cell
        for candidate in candidates:
            working[row][col] = candidate
            search()
            working[row][col] = EMPTY
            if count > 1:
                return

    search()
    return count


def generate_solution() -> Board:
    """Generate a complete valid Sudoku solution using randomized backtracking."""
    board = create_empty_board()

    def fill() -> bool:
        next_cell = _find_next_cell(board)
        if next_cell is None:
            return True
        row, col, candidates = next_cell
        options = list(candidates)
        random.shuffle(options)
        for candidate in options:
            board[row][col] = candidate
            if fill():
                return True
            board[row][col] = EMPTY
        return False

    if not fill():
        raise RuntimeError("Unable to generate a complete Sudoku solution")
    return board


def generate_puzzle(clues: int = DIFFICULTY_CLUES["medium"]) -> tuple[Board, LockedMask, Board]:
    """Generate a uniquely solvable puzzle and return puzzle, lock mask, solution."""
    if type(clues) is not int or not MINIMUM_UNIQUE_CLUES <= clues <= SIZE * SIZE:
        raise ValueError(f"Clues must be an integer from {MINIMUM_UNIQUE_CLUES} to 81")

    for _attempt in range(5):
        solution = generate_solution()
        puzzle = deep_copy(solution)
        positions = [(row, col) for row in range(SIZE) for col in range(SIZE)]
        random.shuffle(positions)
        remaining = SIZE * SIZE
        for row, col in positions:
            if remaining == clues:
                break
            previous = puzzle[row][col]
            puzzle[row][col] = EMPTY
            if count_solutions(puzzle) == 1:
                remaining -= 1
            else:
                puzzle[row][col] = previous
        if remaining == clues:
            locked = [[value != EMPTY for value in row] for row in puzzle]
            return puzzle, locked, solution

    raise RuntimeError(f"Unable to generate a unique puzzle with exactly {clues} clues")


def validate_locked_mask(locked: object) -> LockedMask:
    """Validate and return a 9-by-9 boolean prefilled-cell mask."""
    if not isinstance(locked, list) or len(locked) != SIZE:
        raise ValueError("Locked mask must contain exactly 9 rows")
    for row in locked:
        if not isinstance(row, list) or len(row) != SIZE:
            raise ValueError("Each locked-mask row must contain exactly 9 cells")
        if any(type(value) is not bool for value in row):
            raise ValueError("Locked-mask cells must be booleans")
    return locked


def validate_cell_edit(
    board: Board, locked: LockedMask, row: int, col: int, value: int
) -> None:
    """Raise ``ValueError`` if a proposed edit is malformed, locked, or illegal."""
    validate_board(board)
    validate_locked_mask(locked)
    if not _valid_coordinate(row, col):
        raise ValueError("Row and column must be between 0 and 8")
    if type(value) is not int or not EMPTY <= value <= SIZE:
        raise ValueError("Cell value must be an integer from 0 to 9")
    if locked[row][col]:
        raise ValueError("Prefilled cells cannot be changed")
    if value != EMPTY:
        candidate_board = deep_copy(board)
        candidate_board[row][col] = EMPTY
        if not is_safe(candidate_board, row, col, value):
            raise ValueError("Move conflicts with an existing number")


def next_hint(board: Board, solution: Board) -> tuple[int, int, int] | None:
    """Return the first empty cell with its solution value, or ``None`` if done."""
    validate_board(board)
    validate_board(solution)
    for row in range(SIZE):
        for col in range(SIZE):
            if board[row][col] == EMPTY and is_safe(board, row, col, solution[row][col]):
                return row, col, solution[row][col]
    return None


def is_complete(board: Board, solution: Board) -> bool:
    """Return whether the board is completely filled and matches the solution."""
    validate_board(board)
    validate_board(solution)
    return board == solution
