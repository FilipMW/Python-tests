#!/usr/bin/env bash
# Git repo: api_client.py as it was reviewed (commit 1, the review's base), then a second commit
# in which the user fixed the mutable tags default (finding 1) and added a module docstring,
# which shifts every line down by 2. The review is saved in .code-reviews/ (gitignored).
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
git init -q -b main .
git config user.email "eval@example.com"
git config user.name "eval"
printf '.code-reviews/\n' > .gitignore
cp "$here/api_client_reviewed.py" api_client.py
git add api_client.py .gitignore
git commit -q -m "Add users API client"
base="$(git rev-parse --short HEAD)"
cp "$here/api_client_edited.py" api_client.py
git commit -q -am "Fix shared tags default; add module docstring"
mkdir -p .code-reviews
sed "s/__BASE__/$base/" "$here/review.md" > .code-reviews/2026-12-04-1402-api-client.md
