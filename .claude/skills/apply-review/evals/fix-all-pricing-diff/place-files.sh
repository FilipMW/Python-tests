#!/usr/bin/env bash
set -eu
mkdir -p .eval-files
cp -R "$(dirname "$0")/files/." .eval-files/
bash .eval-files/setup_repo.sh
rm -rf .eval-files
