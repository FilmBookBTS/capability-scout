# Contributing

Thank you for taking the time to help.

## Reporting a problem

Open an issue with the **Bug report** template. Say which edition you use (chat or Claude Code),
the version, the exact message you sent, what you expected and what happened. A short excerpt of
the reply helps. Remove anything private before you post it.

For a security problem, do not open a public issue. Follow [SECURITY.md](SECURITY.md).

## Changes that are welcome

- Fixes for cases where the skill runs when it should not, or does not run when it should, with
  the message that shows the problem.
- Clearer wording in the instructions or the docs.
- New test prompts. Add them as a new task set version in `tests/live/tasks.json`; do not edit
  prompts a recorded run already used.

## Rules for generated files and test results

- All three `SKILL.md` editions and `chatgpt-edition/project-instructions.md` are generated from
  `src/`: edit `src/` and run `python3 -IB tools/build_editions.py`. `python3 -IB tools/build_editions.py --check`
  must pass (it also verifies `docs/HOOK.md` messages against `hooks/scout-activate`).
- Results are rows in `results/ledger.csv`. Rows are never edited or removed. Corrections go in
  `results/annotations.csv`.
- `results/RESULTS.md` and the charts are generated: run `python3 -IB tools/summarize.py` and
  `python3 -IB tools/readme_art.py` and commit the output. Both `--check` commands must pass.
- Run the offline tests before you send a change: `python3 -IB tools/run_offline.py --check-only`
  (or `python3 -I tools/run_offline.py <label>` to append a ledger row).

## Publishing a release

Attach the claude.ai ZIP to every release under the name `capability-scout-claude-ai.zip`, with no
version number. The download link in the README and `docs/INSTALL.md` opens that file on the newest
release, so it stops working if the file is missing or named differently.

## Things to avoid

- Changes that make the skill install, download or connect anything without the user's
  approval.
- Claims in the README that the ledger does not back.
