# Testing

Install the development extra and run:

    ruff check pyccx tests examples
    ruff format --check pyccx tests examples
    pytest --cov=pyccx --cov-branch
    python -m build

Default tests mock exchange traffic. The acceptance matrix records actual
results, remaining gaps and environment versions. CI repeats the same
checks and installs the wheel outside the checkout. Remote CI requires a
separate authorized workflow run.
