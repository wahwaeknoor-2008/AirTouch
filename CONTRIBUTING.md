# Contributing to AirTouch

Thanks for helping! This project is also a learning project, so questions and small improvements are very welcome.

## Set up for development

```bash
git clone YOUR_REPOSITORY_URL
cd AirTouch
python3.12 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

## Run the tests

The tests need **no webcam**. Either of these works:

```bash
python -m unittest discover -s tests -v   # built in
pytest                                    # if you installed requirements-dev.txt
```

Please run them before every commit. A change that touches gestures, the cursor controller or the config
should come with a test.

## Project layout

Read [docs/architecture.md](docs/architecture.md) first - it explains which module does what and how to add a gesture.

## Code style

* Follow [PEP 8](https://peps.python.org/pep-0008/); keep lines to about 100 characters.
* Add type hints to function signatures and a short docstring to every public class and function.
* Comment the **why**, not the what - especially for anything involving maths or tuning numbers.
* Keep modules focused. Logic that does not need a webcam must not import `cv2` or `mediapipe`
  (that is what keeps it testable).
* Never save or upload camera frames. This is a hard rule of the project.
* Mouse-safety rule: any new code path that presses a button must also be covered by `release_all()`.

## Git workflow

1. Create a branch: `git checkout -b feature/short-description`
2. Make small, focused commits with clear messages (`Add scroll invert option`, not `stuff`).
3. Run the tests.
4. Add a line to `CHANGELOG.md` under "Unreleased".
5. Push and open a Pull Request describing *what* changed and *why*, and how you tested it by hand
   (for example "tried it on a MacBook Air M2, macOS 15").

## Reporting bugs

Please include: your Mac model, macOS version, Python version (`python --version`), the full error text,
and what you were doing. For tracking problems, run with `-v` for extra detail and press `D` in the preview
to show the pinch numbers.
