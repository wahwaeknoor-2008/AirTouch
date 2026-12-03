# Contributing to AirTouch

Thanks for considering a contribution!

## Development setup

1. Install Python 3.11 or newer (3.11 is the recommended starting point).
2. Create and activate a virtual environment.
3. Install the project and development tools:

   ```bash
   python -m pip install -e ".[dev]"
   ```

4. Run the test suite:

   ```bash
   pytest
   ```

## Contribution guidelines

- Keep gesture recognition separate from operating-system mouse control.
- Add or update unit tests for behavior changes.
- Do not commit virtual environments, webcam recordings, or downloaded model binaries.
- Explain any new permissions or data collection in the README.
- Prefer small, focused pull requests with clear descriptions.

## Code quality

Use type hints where practical and keep functions focused. Run `ruff check .` before opening a pull request when Ruff is installed.
