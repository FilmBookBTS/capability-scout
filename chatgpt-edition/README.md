# Capability Scout — ChatGPT & Codex Edition

This directory packages Capability Scout as a skills-only plugin for **Codex** and **ChatGPT** (no hooks, no MCP servers, no scripts), generated from the shared single source in [`src/`](../src/) via `python3 -IB tools/build_editions.py`.

## Contents

- `plugin.json` and `.codex-plugin/plugin.json` — portable Agent Plugins manifest and Codex compatibility manifest (registered in [`.agents/plugins/marketplace.json`](../.agents/plugins/marketplace.json))
- `skills/capability-scout/SKILL.md` — skill instructions with a description of at most 450 characters that puts the Skip rules early. OpenAI does not publish an exact listing budget, so this makes truncation less likely but does not guarantee it
- `skills/capability-scout/agents/openai.yaml` — display metadata and `allow_implicit_invocation: true`
- `project-instructions.md` — short paste-in instructions for ChatGPT Projects, ChatGPT Custom Instructions, and Claude Projects
- `acceptance-tests.md` — manual acceptance test suite (T1–T26)
- `plugin-creator-prompt-short.txt` — prompt for ChatGPT's `@plugin-creator` when creating or updating a personal plugin

## Installing in Codex

Add this repository as a marketplace and install the plugin:

```bash
codex plugin marketplace add FilmBookBTS/capability-scout
codex plugin add capability-scout@capability-scout
```

Then restart Codex or the ChatGPT desktop app if open and confirm `Capability Scout` is enabled in **Plugins**.

## Installing in ChatGPT (personal plugin)

Use `plugin-creator-prompt-short.txt` with `@plugin-creator` and attach `skills/capability-scout/SKILL.md` and `acceptance-tests.md`, then optionally paste the short instruction snippet from `project-instructions.md` into your ChatGPT project or custom instructions.

## Using it in ChatGPT: name it

Start each substantive request with `@capability scout` (type `@`, then pick Capability Scout from the menu). In the live tests on 2026-12-27, Scout ran in all 24 runs where it was named this way and started on its own in only 1 of 9 runs where it wasn't named (0 of 3 for a security review, 0 of 3 for a debugging task, 1 of 3, partly, for "which tools can you use").

This is how ChatGPT picks skills, not a setting you've missed: OpenAI's skills guide says the model selects a skill on its own when the skill's name matches your task, and a name like "capability scout" doesn't match tasks such as "review app.py". `allow_implicit_invocation` is already `true`. To avoid typing it each time, paste the custom-instruction line from `project-instructions.md` into Settings > Personalization > Custom instructions (or into each project's instructions). That line hasn't been live tested yet.
