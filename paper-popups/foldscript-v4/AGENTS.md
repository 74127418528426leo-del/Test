# Scope of this directory

Use [LUNA.md](LUNA.md) for each research run. Check the branch and current head first. Existing sources, evidence, tests, engine, release files, workflows, the production sibling and the public website stay unchanged in an ordinary research submission.

Run from this directory. Use Node.js 20 or newer. No downloads or package installation are needed. Execute `node --test tests/*.test.js` and `node lab.js audit` before research. If either fails, report the failure without appending to the broken ledger.

Keep drafts outside the repository. Use `node lab.js record /absolute/path/to/reviewed.json` for one reviewed source. A research commit adds only the two emitted files. Re-audit and compare the published pair to the exact two generated blobs. Inspect the GitHub check for the new commit. A prior run is no evidence for a new submission.

Every entry is research. A control effect, passing replay or changed graph confers no invention or physical certification. Never invent observations, prior art, counts or reviewer approval. Missing physics belongs in a falsifiable hypothesis. A separate maintainer task is needed to extend the trusted solver. Research append rules do not prohibit an explicitly authorized maintainer release.
