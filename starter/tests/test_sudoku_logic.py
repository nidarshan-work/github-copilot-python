import pytest

import sudoku_logic


@pytest.mark.parametrize(
    ("difficulty", "clue_count"),
    [("easy", 40), ("medium", 32), ("hard", 26)],
)
def test_generated_puzzles_have_unique_solutions_and_expected_clues(
    difficulty, clue_count
):
    puzzle, locked, solution = sudoku_logic.generate_puzzle(clue_count)

    assert sudoku_logic.count_solutions(puzzle) == 1
    assert sum(value != 0 for row in puzzle for value in row) == clue_count
    assert locked == [[value != 0 for value in row] for row in puzzle]
    assert sudoku_logic.solve_board(puzzle) == solution
    assert all(
        puzzle[row][col] == solution[row][col]
        for row in range(sudoku_logic.SIZE)
        for col in range(sudoku_logic.SIZE)
        if locked[row][col]
    )


def test_solution_counter_stops_at_requested_limit():
    assert sudoku_logic.count_solutions(sudoku_logic.create_empty_board()) == 2


def test_cell_edit_rejects_locked_and_conflicting_moves():
    board = sudoku_logic.create_empty_board()
    locked = [[False for _ in range(sudoku_logic.SIZE)] for _ in range(sudoku_logic.SIZE)]
    board[0][0] = 4
    locked[0][0] = True

    with pytest.raises(ValueError, match="Prefilled"):
        sudoku_logic.validate_cell_edit(board, locked, 0, 0, 5)
    with pytest.raises(ValueError, match="conflicts"):
        sudoku_logic.validate_cell_edit(board, locked, 0, 1, 4)


def test_hint_returns_first_empty_solution_cell():
    solution = sudoku_logic.generate_solution()
    board = sudoku_logic.deep_copy(solution)
    board[0][0] = sudoku_logic.EMPTY

    assert sudoku_logic.next_hint(board, solution) == (0, 0, solution[0][0])
    assert sudoku_logic.next_hint(solution, solution) is None
