# Copilot Instructions — Flask Sudoku Refactor

- Stack: Python 3, Flask, pytest, vanilla/modern CSS & JS (keep dependencies minimal).
- Architecture: Separate puzzle generation, unique-solution validation, Flask routes, and UI state into modular files.
- Code quality: Use type hints, docstrings, consistent JSON error responses, and no silent exceptions.
- Testing: Run `pytest` after every change; keep unit tests independent of Flask request state where possible.
- UI/UX: Support light & dark themes, alternating 3x3 block colors, mobile/desktop responsiveness, and keyboard accessibility.
- Workflow: Propose a short plan before multi-file edits; do not invent endpoints or remove existing features without asking.