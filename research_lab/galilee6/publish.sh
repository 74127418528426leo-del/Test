#!/usr/bin/env bash
# Publish only generated data on a per-run branch. No working tree or primary branch edits.
set -euo pipefail
[[ "$GITHUB_RUN_ID" =~ ^[0-9]+$ && "$STAGE" =~ ^[0-5]$ ]]
ref="refs/heads/galilee6-progress-$GITHUB_RUN_ID"
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
parent=()
if git ls-remote --exit-code --heads origin "$ref" >/dev/null; then
    git fetch --no-tags --depth=1 origin "$ref"
    parent=(-p "$(git rev-parse FETCH_HEAD)")
elif [[ "$STAGE" != 0 ]]; then
    echo 'Missing previous chart branch'
    exit 1
fi
export GIT_INDEX_FILE="$RUNNER_TEMP/galilee-report.index"
git read-tree --empty
git add -f -- report/README.md report/state.json "report/chart-$STAGE.svg"
tree=$(git write-tree --prefix=report/)
commit=$(git commit-tree "$tree" "${parent[@]}" -m "Record Galilee 6 CPU checkpoint $STAGE for run $GITHUB_RUN_ID")
git push origin "$commit:$ref"
echo "$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/tree/galilee6-progress-$GITHUB_RUN_ID"
