# Capability Scout (Claude Code Plugin)

Before substantial work, Capability Scout checks which skills, plugins, and MCP servers actually work in the current session, selects the best option for each part of the task, flags missing or clearly better capabilities without installing anything, and guards install/download shell commands behind user confirmation.

## Components

- `skills/capability-scout/SKILL.md` — capability assessment, selection, marketplace gating, and approval boundary instructions
- `hooks/hooks.json` and `hooks/scout-activate` — default-on `UserPromptSubmit` activation hook, `PostToolUse` confirmation tracker, and `PreToolUse` Bash install/download approval guard (`CAPABILITY_SCOUT_HOOK=off` disables the hook)
- `bin/scout-probe` — passive plugin/skill inventory (`scout-probe inventory`), opt-in live MCP health check (`--check-mcp`), and cached marketplace search (`scout-probe search`)
- `lib/scout_store.py` — owner-only (`0700`/`0600`) per-session state storage with hashed keyword digests, 7-day read-time expiry, and bounded per-session file locks

## Privacy and Network Behavior

- The activation hook makes no network calls and stores only one-way 12-character SHA-256 keyword digests and numeric counters under `$CLAUDE_PLUGIN_DATA/state/` (or `<tempdir>/capability-scout-<uid>`).
- `scout-probe inventory` is passive by default and runs only `claude plugin list --json`. Live MCP probes run only when `--check-mcp` is explicitly passed.
- Full documentation, benchmark results, and security details live in the [repository root](../../README.md).
