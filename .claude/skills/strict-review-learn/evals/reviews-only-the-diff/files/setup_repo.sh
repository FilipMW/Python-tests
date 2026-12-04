#!/usr/bin/env bash
# Builds a git repo in the current folder: pricing.py committed in its base form,
# then changed in the working tree (an uncommitted applyDiscount function).
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
git init -q -b main .
git config user.email "eval@example.com"
git config user.name "eval"
cp "$here/pricing_base.py" pricing.py
git add pricing.py
git commit -q -m "Add pricing"
cp "$here/pricing_changed.py" pricing.py
