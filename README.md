# GPA Calculator

A small Flask website for learning DevOps. Each change is checked, packaged as
a Docker image and deployed to a Linux server by GitHub Actions.

- [Run it on your computer](#run-it-on-your-computer)
- [How the pipeline works](#how-the-pipeline-works)
- [Set up the server and GitHub](#set-up-the-server-and-github)
- [Demonstration guide](#demonstration-guide)
- [Monitoring and logs](#monitoring-and-logs)
- [Failure scenarios](FAILURE_SCENARIOS.md) (separate page)

## Project structure

```text
gpa-calculator/
  app.py                 GPA calculation and academic standing
  web.py                 Flask website and the /health endpoint
  templates/index.html   The page
  test_app.py            Tests for the logic and the website
  requirements.txt       Python packages
  Dockerfile             Recipe for the Docker image
  deploy.sh              Runs on the server: deploy, check, restore
  FAILURE_SCENARIOS.md   How to break each stage on purpose
  .github/workflows/
    pipeline.yml         Lint, test, build, deploy
    rollback.yml         Restore an older image by hand
```

## Run it on your computer

You need [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
uv venv --python 3.11
source .venv/bin/activate          # Windows: .venv\Scripts\activate
uv pip install -r requirements.txt
python web.py
```

Open <http://localhost:8000>. Three As and a B with equal credits give 3.75.

Run the same checks as the pipeline:

```bash
flake8 app.py web.py test_app.py   # no output means it passed
pytest
```

Run the website in Docker. Stop `python web.py` first, because both use port
8000.

```bash
docker build -t gpa-calculator:v1 .
docker run --rm -p 8000:8000 gpa-calculator:v1
```

### GPA rules

GPA = total of (grade points × credits) ÷ total credits. For an A with 3
credits and a B with 1 credit: (12 + 3) ÷ (3 + 1) = 3.75.

| GPA | Standing |
|-----|----------|
| 3.5 or higher | Dean's List |
| 2.0 to below 3.5 | Good Standing |
| Below 2.0 | Academic Probation |

Unknown grades, empty input, and credits that are not between 0 and 30 are
rejected. Zero is rejected too. These rules are examples, and schools set their
own.

## How the pipeline works

```mermaid
flowchart TD
    dev[Developer] -->|opens a pull request| lint
    dev -->|merges into main| lint

    subgraph actions[GitHub Actions: pipeline.yml]
        lint[1. Lint<br/>flake8] --> test[2. Test<br/>pytest]
        test --> build[3. Build<br/>Docker image]
        build --> event{Push to main?}
        event -->|No, pull request| stop[Stop]
        event -->|Yes| deploy[4. Deploy<br/>over SSH]
    end

    event -->|Yes, push the image| ghcr[(GHCR<br/>one image per commit)]

    subgraph server[Linux server: deploy.sh]
        nginx[Nginx] -->|127.0.0.1:8000| keep
        start[Start the new version] --> health{Is /health OK?}
        health -->|Yes| keep[Keep it and<br/>save its version]
        health -->|No| restore[Restore the last<br/>working version]
    end

    visitor[Visitor] --> nginx
    deploy --> start
    ghcr -->|pull| start
    rollback[rollback.yml<br/>started by hand] -->|older commit SHA| start
```

| Event | Lint | Test | Build image | Publish image | Deploy |
|-------|------|------|-------------|---------------|--------|
| Pull request to `main` | Yes | Yes | Yes | No | No |
| Push or merge to `main` | Yes | Yes | Yes | Yes | Yes |

`needs:` makes each job wait for the one before it. If a job fails, the later
jobs are skipped.

**Deploying** replaces the running container, so the website is unavailable for
a few seconds. The script then requests `/health` for up to about 30 seconds. If
the new version never answers, the script starts the last working version again
and still marks the job as failed.

**Versions** are commit SHAs. The page footer shows the first seven characters
of the version that is running.

## Set up the server and GitHub

> **Do this before pushing to `main`.** Every push to `main` deploys.

### 1. Prepare the server

You need a Linux server that:

- has [Docker](https://docs.docker.com/engine/install/) and `curl`
- has an x86-64 (AMD64) processor, because GitHub's runner builds for that type
- accepts SSH on port 22 and web traffic on ports 80 and 443. Check both the
  server's firewall and your cloud provider's.
- has Nginx with a domain name pointing at the server

The container listens only on `127.0.0.1:8000`, so visitors cannot reach it
directly. Nginx receives each request and passes it on. The `server` block for
your domain needs this:

```nginx
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
}
```

Run `nginx -t` to check the file, then `systemctl reload nginx`.

### 2. Create a deployment key

Run this on your own computer. Press Enter twice for no passphrase, because
nobody can type one during a deployment.

```bash
ssh-keygen -t ed25519 -f deploy_key -C "github-actions"
ssh-copy-id -i deploy_key.pub root@YOUR_SERVER_IP
```

`.gitignore` already excludes these files. Never commit the private key. The
workshop uses `root` to stay short. For a real project, use a separate
deployment account.

### 3. Record the server's identity

```bash
ssh-keyscan -t ed25519 YOUR_SERVER_IP > known_hosts
ssh-keygen -lf known_hosts
```

In your provider's web console for the server, run the command below. Both
fingerprints (`SHA256:...`) must match. This proves that the key came from your
server.

```bash
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

### 4. Add the repository secrets

In GitHub, open **Settings > Secrets and variables > Actions**.

| Secret | Value |
|--------|-------|
| `SSHKEY` | Everything in `deploy_key`, including the first and last lines |
| `IP` | The full SSH destination, such as `root@203.0.113.10`, not only the address |
| `KNOWN_HOSTS` | Everything in `known_hosts` |

You do not add a registry password. GitHub gives each job a temporary
`GITHUB_TOKEN`, which the pipeline uses for GHCR.

### 5. Protect `main`

Add a branch protection rule for `main` that requires a pull request and the
`lint`, `test` and `build` checks. Without it, people can still merge a pull
request that failed.

### Using a fork

Change the image name in `pipeline.yml` and `deploy.sh` to
`ghcr.io/YOUR_NAME/gpa-calculator`. Use lowercase only.

## Demonstration guide

### Before the session

1. Complete the setup above and merge a change into `main`.
2. Check that all four jobs pass and `https://YOUR_DOMAIN` opens.
3. Make a second small change and merge it, so there are two versions to choose
   from. Write down both full commit SHAs.
4. Keep these tabs open: the website, the **Actions** page and
   [Failure scenarios](FAILURE_SCENARIOS.md).

### 1. Show the website

Click **Calculate** with the example courses. The GPA is 3.75. Point out the
version in the footer, then open `/health` to see the full version.

### 2. Release a change

1. Create a branch:

   ```bash
   git switch main && git pull
   git switch -c change-intro
   ```

2. In `templates/index.html`, edit the sentence under the heading.
3. Commit and push it:

   ```bash
   git commit -am "Change the intro text"
   git push -u origin change-intro
   ```

4. Open a pull request. Lint, test and build run. Deploy is skipped.
5. Merge it. All four jobs run this time.
6. Refresh the website. The sentence and the footer version have changed.

### 3. Break the pipeline

Follow scenarios 1 to 3 in [Failure scenarios](FAILURE_SCENARIOS.md). Ask the
group to predict which job will fail before each run.

### 4. Watch the automatic restore

Follow scenario 4. The deploy job fails, but the website comes back with the
old version.

### 5. Roll back by hand

Scenario 5 is a bug that passes every check. To restore an older version:

1. Copy the full SHA of a working commit from the repository's commit list. It
   must be a commit that the pipeline published.
2. Open **Actions > Roll back > Run workflow** and paste the SHA.
3. Refresh the website and check the footer.

Nothing is rebuilt, because the image is still in GHCR. A rollback does not
change the code in `main`, so the next merge deploys `main` again. Fix or
revert the bug first.

### No server? Practise locally

`deploy.sh` also works with images on your own computer. Run
`docker build -t gpa-calculator:v1 .`, change the page, then build it again as
`v2`.

```bash
export IMAGE=gpa-calculator
bash deploy.sh v1
bash deploy.sh v2
bash deploy.sh v1                  # roll back
```

Clean up with `docker rm -f gpa-calculator` and
`rm ~/.gpa-calculator-version`.

## Monitoring and logs

Tests check the code before release. Monitoring watches the running website.
Run these commands on the server.

| Signal | Question | How to check |
|--------|----------|--------------|
| Uptime | Does `/health` respond? | `curl http://localhost:8000/health` or `docker ps` |
| Errors | Are requests failing? | `docker logs gpa-calculator`, then look for `status=500` |
| Speed | Are pages slower? | `duration_ms=` in the same logs |
| Resources | Is memory or disk space running out? | `docker stats --no-stream` and `df -h` |

A log line looks like this:

```text
2026-01-15 10:30:00,123 INFO method=POST path='/' status=200 duration_ms=4.2
```

Docker also calls `/health` every 30 seconds and shows `healthy` or `unhealthy`
in `docker ps`. It does not send alerts. For alerts, point an uptime monitoring
service at `https://YOUR_DOMAIN/health`.

Old images stay on the server. If disk space runs low, run
`docker image prune -a`. It removes every image that no container uses,
including images from other projects. GHCR still has the published versions.

## When something goes wrong

| Message | Likely cause |
|---------|--------------|
| `Add the KNOWN_HOSTS repository secret` | A secret is missing |
| `Host key verification failed` | `KNOWN_HOSTS` does not match the server |
| `Permission denied (publickey)` | `IP` has no `root@`, or the server does not have the public key |
| `docker: command not found` | Docker is not installed on the server |
| `exec format error` | The server has an ARM processor |
| Deploy passes, but the page does not open | A firewall blocks ports 80 and 443, or the domain does not point at the server |
| `502 Bad Gateway` | Nginx works, but nothing answers on `127.0.0.1:8000`. Check `docker ps` |
