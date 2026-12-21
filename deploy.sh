#!/usr/bin/env bash
# Deploy one version of the website, or restore the last one that worked.
#
# Usage: bash deploy.sh COMMIT_SHA
#
# The pipeline runs this script on the server over SSH. The server needs
# Docker and curl.

set -euo pipefail

# These defaults can be changed with environment variables for local practice.
IMAGE="${IMAGE:-ghcr.io/ahmad-thiab/gpa-calculator}"
CONTAINER="${CONTAINER:-gpa-calculator}"
PORT="${PORT:-8000}"
VERSION_FILE="${VERSION_FILE:-$HOME/.$CONTAINER-version}"

# Replace the running container with the given version. The 127.0.0.1 address
# keeps the port private: visitors reach the website through Nginx.
start_container() {
  local version="$1"
  docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
  docker run -d \
    --name "$CONTAINER" \
    --restart unless-stopped \
    --log-opt max-size=10m --log-opt max-file=3 \
    -p "127.0.0.1:$PORT:8000" \
    -e APP_VERSION="$version" \
    "$IMAGE:$version" >/dev/null
}

# Ask /health for up to about 30 seconds. Succeed on the first good answer.
is_healthy() {
  local attempt
  for attempt in {1..15}; do
    if curl -fsS --max-time 3 "http://127.0.0.1:$PORT/health" 2>/dev/null; then
      echo
      return 0
    fi
    echo "Waiting for the website ($attempt/15)"
    sleep 2
  done
  return 1
}

main() {
  local new_version="${1:?Usage: bash deploy.sh COMMIT_SHA}"
  local previous_version=""
  if [ -f "$VERSION_FILE" ]; then
    previous_version="$(cat "$VERSION_FILE")"
  fi

  # Get the image before touching the running website. If this fails, the
  # script stops here and the current version keeps running.
  echo "Getting $IMAGE:$new_version"
  docker image inspect "$IMAGE:$new_version" >/dev/null 2>&1 ||
    docker pull "$IMAGE:$new_version"

  echo "Starting $new_version"
  if start_container "$new_version" && is_healthy; then
    echo "$new_version" > "$VERSION_FILE"
    echo "Deployed $new_version"
    return 0
  fi

  echo "ERROR: $new_version is not healthy. Its last log lines:"
  docker logs --tail 20 "$CONTAINER" 2>&1 || true

  if [ -z "$previous_version" ]; then
    docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
    echo "ERROR: There is no previous version to restore."
    return 1
  fi

  echo "Restoring $previous_version"
  if start_container "$previous_version" && is_healthy; then
    echo "Restored $previous_version"
  else
    echo "ERROR: The previous version is not healthy either. Check the server."
  fi

  # The new release failed, even if the old one is back. Mark the job failed.
  return 1
}

# Everything is in functions so that bash reads the whole script before it
# starts. This matters because the script arrives over SSH.
main "$@"
