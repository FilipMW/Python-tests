#!/usr/bin/env bash
# Clones the third-party RealWorld apps at pinned commits (they're not committed to this repo).
# Safe to re-run: existing clones are only moved to the pinned commit.
# Works in Git Bash on Windows and in the Jenkins container.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

fetch_pinned() {  # <dir> <repo url> <commit>
  local dir="$ROOT/$1" url="$2" sha="$3"
  if [ ! -d "$dir/.git" ]; then
    git init -q "$dir"
    git -C "$dir" remote add origin "$url"
  fi
  if [ "$(git -C "$dir" rev-parse HEAD 2>/dev/null || true)" != "$sha" ]; then
    git -C "$dir" fetch -q --depth 1 origin "$sha"
    git -C "$dir" checkout -q --detach FETCH_HEAD
  fi
  echo "$1 @ ${sha:0:10}"
}

fetch_pinned apps/realworld/backend  https://github.com/nsidnev/fastapi-realworld-example-app      029eb7781c60d5f563ee8990a0cbfb79b244538c
fetch_pinned apps/realworld/frontend https://github.com/khaledosman/react-redux-realworld-example-app 53b0b4c0b8c371053a8d082ff9a42bfae68f3755
