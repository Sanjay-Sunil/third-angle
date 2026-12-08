#!/usr/bin/env bash
# Stage space/ + the thirdangle package and push it to the Hugging Face Space.
set -euo pipefail
SPACE=${SPACE:-zxnjxd/third-angle-factory}
STAGE=$(mktemp -d)
cp space/Dockerfile space/README.md space/app.py "$STAGE/"
cp pyproject.toml LICENSE "$STAGE/"
rsync -a --exclude __pycache__ thirdangle "$STAGE/"
hf repos create "$SPACE" --repo-type space --space-sdk docker --exist-ok >/dev/null 2>&1 || true
hf upload "$SPACE" "$STAGE" . --repo-type space --commit-message "${MSG:-Deploy factory API}"
echo "https://huggingface.co/spaces/$SPACE"
