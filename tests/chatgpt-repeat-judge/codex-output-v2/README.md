# Codex blind scoring, second run (2026-12-27)

Why a second run: the first run (`../codex-output/`) scored excerpts that left out the step
lines of T3 runs 2 and 3, and `CHANGELOG.md` with a summary of the tester's results was in the
clone Codex could read. This run fixes both.

- Judge: codex-cli 0.180.0 (the Codex app's build), model gpt-6.3-astra, reasoning xhigh,
  `--sandbox read-only`, `-c approval_policy="never"`, run on the owner's Mac.
- Capability Scout not installed in Codex: `codex plugin list` hung, so the files were checked
  instead. `~/.codex/config.toml` registers the marketplace but has no plugin entry for it,
  `~/.codex/plugins/cache/capability-scout` is empty, and no Scout skill is in `~/.codex/skills`
  or `~/.agents/skills`.
- Input: a fresh single-branch clone of `claude/chatgpt-judge-bundle-2` (2bb2e45). That branch
  holds only `tests/chatgpt-repeat-judge/` (without the first run's output), the ChatGPT skill,
  its manifests and project instructions, and `README.md`. No `results/` and no `CHANGELOG.md`.
  A grep for the summary figures ("30 of 30", "1 of 9") found nothing.
- Transcripts: full ChatGPT page text for all 27 files, including the T3 step lines.
- Prompts: `JUDGE.md` (scoring, 180 s, exit 0) and `ACTIVATION-REVIEW.md` (43 s, exit 0).
- What Codex read, from its logs: the scoring run listed and read `transcripts/*.txt` and the
  skill's `SKILL.md`, nothing else and no web lookups. The activation run read the skill, its
  `openai.yaml`, both `plugin.json` files and `project-instructions.md`, and fetched two OpenAI
  pages (the build-skills guide and the Projects help article), which its prompt allows.
  Neither run read any local path outside the bundle.
- The "24/24" figure in `activation.md` comes from `ACTIVATION-REVIEW.md` itself, which states
  it as background.
- `scores.json` is Codex's output, re-typed from the Mac session's verbatim report and checked
  to parse (27 transcripts plus `_summary`). `activation.md` is its activation review, verbatim.
