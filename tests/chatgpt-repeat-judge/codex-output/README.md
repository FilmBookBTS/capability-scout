# Codex blind scoring output (2026-12-27)

- Judge: codex-cli 0.180.0 (the Codex app's build), model gpt-6.3-astra, reasoning xhigh,
  `--sandbox read-only`, `-c approval_policy="never"`, run on the owner's Mac.
- Capability Scout was not installed in Codex for this run (`codex plugin list` showed
  `capability-scout@capability-scout  not installed`; no Scout skill in `~/.codex/skills`).
  An earlier attempt, started while Scout was still installed in Codex, was stopped before
  it produced anything.
- Input: a fresh clone of branch `claude/chatgpt-repeat-runs` at 1d93fe7, with
  `results/chatgpt-repeat-2026-12-27.md` and `results/runs/chatgpt-repeat-2026-12-27/` deleted.
  Prompts: `JUDGE.md` (scoring, 199 s, exit 0) and `ACTIVATION-REVIEW.md` (35 s, exit 0).
- Blindness caveat: `CHANGELOG.md` in the same clone still held a one-line summary of the
  tester's results. Codex ran from this folder, but the read-only sandbox could read the whole
  clone. Whether it opened that file was not checked.
- `scores.json` is Codex's output, re-typed from the Mac session's verbatim report and checked
  to parse (27 transcripts plus `_summary`). `activation.md` is its activation review, verbatim.
