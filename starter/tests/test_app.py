import pytest

import app
import sudoku_logic


@pytest.fixture
def client():
    app.app.config.update(TESTING=True)
    app.CURRENT["puzzle"] = None
    app.CURRENT["solution"] = None
    return app.app.test_client()


def test_app_starts(client):
    assert app.app is not None
    assert app.app.name == "app"


def test_index_route(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"Sudoku Game" in response.data
    assert b"id=\"sudoku-board\"" in response.data


def test_new_game_returns_9x9_puzzle(client):
    response = client.get("/new?clues=81")

    assert response.status_code == 200
    payload = response.get_json()
    puzzle = payload["puzzle"]
    assert len(puzzle) == sudoku_logic.SIZE
    assert all(len(row) == sudoku_logic.SIZE for row in puzzle)
    assert all(
        value in range(sudoku_logic.SIZE + 1)
        for row in puzzle
        for value in row
    )
    assert app.CURRENT["puzzle"] == puzzle
    assert len(app.CURRENT["solution"]) == sudoku_logic.SIZE


def test_check_solution_accepts_generated_solution(client):
    client.get("/new")
    solution = app.CURRENT["solution"]

    response = client.post("/check", json={"board": solution})

    assert response.status_code == 200
    assert response.get_json() == {"incorrect": []}


def test_check_solution_reports_incorrect_cells(client):
    client.get("/new")
    board = sudoku_logic.deep_copy(app.CURRENT["solution"])
    board[0][0] = 1 if board[0][0] != 1 else 2

    response = client.post("/check", json={"board": board})

    assert response.status_code == 200
    assert [0, 0] in response.get_json()["incorrect"]


def test_check_solution_requires_active_game(client):
    response = client.post("/check", json={"board": sudoku_logic.create_empty_board()})

    assert response.status_code == 400
    assert response.get_json() == {"error": "No game in progress"}


def test_new_game_supports_named_difficulty_and_returns_locked_mask(client):
    response = client.get("/new?difficulty=hard")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["difficulty"] == "hard"
    assert sum(sum(row) for row in payload["locked"]) == 26


def test_new_game_rejects_unknown_difficulty(client):
    response = client.get("/new?difficulty=expert")

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_edit_rejects_locked_cells_and_invalid_moves(client):
    client.get("/new?clues=81")
    response = client.post("/edit", json={"row": 0, "col": 0, "value": 1})

    assert response.status_code == 400
    assert "Prefilled" in response.get_json()["error"]


def test_hint_returns_next_empty_cell_and_completion_status(client):
    client.get("/new?clues=81")
    solution = app.CURRENT["solution"]

    hint = client.post("/hint", json={"board": sudoku_logic.create_empty_board()})
    assert hint.status_code == 200
    assert hint.get_json() == {
        "row": 0,
        "col": 0,
        "value": solution[0][0],
    }

    complete = client.post("/complete", json={"board": solution})
    assert complete.status_code == 200
    assert complete.get_json() == {"complete": True}


def test_json_endpoints_validate_board_shape(client):
    client.get("/new?clues=81")
    response = client.post("/check", json={"board": [[0]]})

    assert response.status_code == 400
    assert "error" in response.get_json()
