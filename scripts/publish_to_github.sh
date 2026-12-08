#!/usr/bin/env bash
# Run only after reviewing reports/PULL_REQUEST.md and separately approving the action.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
branch=archive/dabook-initial-research-release
case "${1:-check}" in
  check)
    python3 scripts/check_catalog.py
    python3 scripts/check_repository.py
    python3 -m unittest discover -s tests -v
    ;;
  push-approved)
    [[ "$(git branch --show-current)" == "$branch" ]]
    [[ -z "$(git status --porcelain)" ]]
    git push -u origin "$branch"
    git fetch origin "$branch"
    [[ "$(git rev-parse HEAD)" == "$(git rev-parse FETCH_HEAD)" ]]
    ;;
  pr-approved)
    gh pr create --repo zitterbewegung/dabook --head "$branch" --base main --draft \
      --title "Release daBook research archive: eight families and audited claim catalogue" \
      --body-file reports/PULL_REQUEST.md
    ;;
  *) echo "Usage: $0 [check|push-approved|pr-approved]" >&2; exit 2 ;;
esac
