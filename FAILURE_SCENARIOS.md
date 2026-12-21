# Failure scenarios

The project passes every stage as provided. These changes break one stage at a
time, on purpose.

| Scenario | Lint | Test | Build | Deploy |
|----------|------|------|-------|--------|
| 1. Unused import | FAIL | SKIP | SKIP | SKIP |
| 2. Wrong grade points | PASS | FAIL | SKIP | SKIP |
| 3. Broken Dockerfile | PASS | PASS | FAIL | SKIP |
| 4. App crashes on start | PASS | PASS | PASS | FAIL, old version restored |
| 5. Bug that no test covers | PASS | PASS | PASS | PASS, roll back by hand |

The table shows a push to `main`. In a pull request, scenarios 1 to 3 fail the
same way, and Deploy is always skipped.

## How to run a scenario

Start each scenario from an up-to-date `main`:

```bash
git switch main && git pull
git switch -c scenario-1
```

Make the change, commit it, push the branch and open a pull request.

- **Scenarios 1 to 3:** do not merge. Close the pull request afterwards.
- **Scenarios 4 and 5:** merge, because the problem only appears on the server.
  Afterwards, use the **Revert** button on the merged pull request and merge the
  revert.

To undo a change that you have not committed, run `git restore FILE`.

## 1. Lint: unused import

In `app.py`, add `import os` between the description at the top and
`GRADE_POINTS`, with a blank line before and after it.

**See it locally:** `flake8 app.py web.py test_app.py`

```text
app.py:3:1: F401 'os' imported but unused
```

**Lesson:** lint finds mistakes without running the code. It cannot prove that
the GPA is right.

## 2. Test: wrong grade points

In `app.py`, change `"A": 4.0` to `"A": 3.0`.

**See it locally:** `pytest`

```text
FAILED test_app.py::test_letter_to_points - AssertionError: assert 3.0 == 4.0
```

**Lesson:** the code is valid Python, so lint passes. Only a test knows that an
A is worth 4.0.

## 3. Build: broken Dockerfile

In `Dockerfile`, change `COPY requirements.txt .` to `COPY requirement.txt .`

**See it locally:** `docker build -t gpa-calculator:broken .`

Docker reports that `requirement.txt` was not found. The exact wording depends
on the Docker version.

**Lesson:** the Python code is fine, but it cannot be packaged. No image is
published, so there is nothing to deploy.

## 4. Deploy: app crashes on start

There must already be a working version on the server.

In the last line of `Dockerfile`, change `web:app` to `web:application`.

The image builds, but Gunicorn cannot find the app when the container starts.
The deploy log shows this, with the real commit SHAs:

```text
ERROR: NEW_SHA is not healthy. Its last log lines:
Failed to find attribute 'application' in 'web'.
Restoring OLD_SHA
{"status":"ok","version":"OLD_SHA"}
Restored OLD_SHA
```

The website is down for about 30 seconds while the script waits, then the old
version returns. The job stays red because the new release failed.

**See it locally:** follow "No server? Practise locally" in the
[README](README.md#no-server-practise-locally). Deploy `v1`, build the broken
image as `v2`, then deploy `v2`.

**Lesson:** a container that starts is not the same as a website that works. The
health check tells them apart.

## 5. After release: a bug that no test covers

In `app.py`, change `"A-": 3.7` to `"A-": 2.7`.

Every stage passes and `/health` is fine, but the website now gives a wrong GPA
for an A-.

1. Show the wrong result on the website.
2. [Roll back by hand](README.md#5-roll-back-by-hand) to restore the service.
3. Revert the change.
4. Add the missing test to `test_letter_to_points`, so this cannot happen again:

   ```python
   assert letter_to_points("A-") == 3.7
   ```

**Lesson:** a pipeline only catches what it checks. Restore the service first,
then fix the bug and add a test.
