# Contributing to GreenGap

Thank you for your interest in GreenGap! This project is a **Professional Demo** intended to explore architectural patterns in agentic AI coding.

## Design Philosophy

Any contributions should adhere to the core philosophy:
1.  **Functional Clarity**: Game mechanics should teach themselves.
2.  **Engine/View Separation**: Physics stays in `engine.py`, Biology stays in `plants.py`.
3.  **KISS**: Keep It Simple, Stupid. No over-engineering.

## Development Workflow

1.  **Setup**:
    ```bash
    pip install -r requirements.txt
    ```
2.  **Run**:
    ```bash
    python run_game.py
    ```
3.  **Test**:
    ```bash
    pytest tests/
    ```
    *Ensure all regression tests pass before submitting!*

## Pull Request Process

1.  Ensure your code adheres to PEP 8.
2.  Update `docs/` if you change architectural components.
3.  Add tests for any new mechanics (see `tests/test_solvability.py`).

## License

By contributing, you agree that your contributions will be licensed under its MIT License.
