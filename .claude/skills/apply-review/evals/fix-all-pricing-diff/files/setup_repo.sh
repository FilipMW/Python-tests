#!/usr/bin/env bash
# Git repo: pricing.py committed in its base form, applyDiscount added uncommitted,
# and the strict-review of that change saved in .code-reviews/ (gitignored).
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
git init -q -b main .
git config user.email "eval@example.com"
git config user.name "eval"
cp "$here/pricing_base.py" pricing.py
printf '.code-reviews/\n' > .gitignore
git add pricing.py .gitignore
git commit -q -m "Add pricing"
cp "$here/pricing_changed.py" pricing.py
mkdir -p .code-reviews
sed "s/__BASE__/$(git rev-parse --short HEAD)/" "$here/review.md" > .code-reviews/2026-12-04-1619-pricing-diff.md
