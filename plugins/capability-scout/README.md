# Capability Scout (Claude Code Plugin)

Before substantial work, Capability Scout checks which skills, plugins, and MCP servers actually work in the current session, selects the best option for each part of the task, flags missing or clearly better capabilities without installing anything, and guards install/download shell commands behind user confirmation.

## Components

- `skills/capability-scout/SKILL.md` — capability assessment, selection, marketplace gating, and approval boundary instructions
- `hooks/hooks.json` and `hooks/scout-activate` — default-on `UserPromptSubmit` activation hook, `PostToolUse` confirmation tracker, and `PreToolUse` Bash install/download approval guard (`CAPABILITY_SCOUT_HOOK=off` disables all of it; `CAPABILITY_SCOUT_ACTIVATION=off` or `CAPABILITY_SCOUT_GUARD=off` disables one part). The guard pattern-matches command text: it is a reminder that asks you, not a sandbox
- `bin/scout-probe` — passive plugin/skill inventory (`scout-probe inventory`), opt-in live MCP health check (`--check-mcp NAME` for one server, `--check-mcp` for all), and cached marketplace search (`scout-probe search`)
- `lib/scout_store.py` — owner-only (`0700`/`0600`) per-session state storage with hashed keyword digests, 7-day read-time expiry, and bounded per-session file locks

## Privacy and Network Behavior

- The activation hook makes no network calls and stores only unsalted 12-character SHA-256 digests (task keywords, agent, message and tool-use ids), one intent word and numeric counters under `$CLAUDE_PLUGIN_DATA/state/` (or `<tempdir>/capability-scout-<uid>`).
- `scout-probe inventory` is passive by default and runs only `claude plugin list --json`. Live MCP probes run only when `--check-mcp` is explicitly passed; they start local MCP servers or contact remote ones. Marketplace sources are shown without user info, ports, queries or local paths.
- Full documentation, benchmark results, and security details live in the [repository root](../../README.md).
