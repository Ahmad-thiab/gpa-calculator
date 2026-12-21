# GPA Calculator

A small Python app for learning DevOps and CI/CD. It converts letter grades to
grade points, calculates a GPA weighted by credit hours, and reports academic
standing.

## Project structure

```text
gpa-calculator/
  app.py             The application
  test_app.py        Unit tests
  requirements.txt   Tools used to check the code (pytest and flake8)
  README.md          This guide
  .gitignore         Files Git should not track
  .github/workflows/python-ci.yml   The GitHub Actions pipeline
```

## Setup

You need [uv](https://docs.astral.sh/uv/getting-started/installation/).
Run these commands from the `gpa-calculator` folder:

```bash
uv venv --python 3.11
source .venv/bin/activate
uv pip install -r requirements.txt
```

On Windows, activate with `.venv\Scripts\activate` instead. The build commands
below need a Unix-style shell with `zip`, such as WSL.

Run the app:

```bash
python app.py
```

## The three stages

GitHub Actions runs these stages on every push to `main` and every pull request
targeting `main`. You can also run them locally.

Run the stages in order. If one fails, fix it before moving on.

### 1. Lint

Checks the code for style problems and simple mistakes without running it.
No output means it passed.

```bash
flake8 app.py test_app.py
```

### 2. Test

Checks that the code gives the right answers.

```bash
pytest
```

### 3. Build

Checks that the required files exist, packages them into `app.zip`, then checks
the archive. The `&&` stops the build at the first failure.

```bash
rm -f app.zip &&
test -f app.py &&
test -f requirements.txt &&
test -f README.md &&
zip app.zip app.py requirements.txt README.md &&
unzip -t app.zip
```

## How the app behaves

| Input | Result |
|-------|--------|
| Unknown grade, such as `Z` | `ValueError` |
| Negative credit hours | `ValueError` |
| No courses, or zero total credit hours | GPA of `0.0` |

| GPA | Standing |
|-----|----------|
| 3.5 or higher | Dean's List |
| 2.0 to below 3.5 | Good Standing |
| Below 2.0 | Academic Probation |

These grade points and cutoffs are examples. Schools set their own.

## Optional: break the pipeline on purpose

The project passes every stage as provided. Try one scenario at a time, run the
stages in order, then undo the change.

| Scenario | Lint | Test | Build |
|----------|------|------|-------|
| 1. Unused import | FAIL | SKIP | SKIP |
| 2. Wrong grade mapping | PASS | FAIL | SKIP |
| 3. Missing build file | PASS | PASS | FAIL |

"SKIP" means you stop there, as a pipeline would.

### Scenario 1: unused import

In `app.py`, add `import os` on its own line, with a blank line before and
after it, between the description at the top and `GRADE_POINTS`.

Lint reports `F401 'os' imported but unused`. **Undo:** remove the import.

### Scenario 2: wrong grade mapping

In `app.py`, change `"A": 4.0` to `"A": 3.0`.

Lint passes because the code is valid Python, but the tests fail because the
answer is wrong. **Undo:** change it back to `4.0`.

### Scenario 3: missing build file

Rename a file that the build needs:

```bash
mv README.md README.backup.md
```

Lint and tests pass, but the build stops at `test -f README.md` and no `app.zip`
is created. This check prints no message; run `echo $?` straight afterwards to
see the failing exit code, `1`.

**Undo:**

```bash
mv README.backup.md README.md
```
