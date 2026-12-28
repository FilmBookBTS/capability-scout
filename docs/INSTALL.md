# Installing Capability Scout

There are three editions, all generated from the same shared source in `src/`. Pick the one for the product you use.

| Edition | For | What it contains |
|---|---|---|
| Chat edition | claude.ai chat (web, desktop or mobile app) | one instruction file, `chat-edition/capability-scout/SKILL.md` |
| Claude Code plugin | Claude Code, the command-line tool | the instructions, a passive/opt-in probe script (`scout-probe`), an activation hook, and a `PreToolUse` Bash approval guard |
| ChatGPT / Codex edition | OpenAI Codex and ChatGPT (Plugins / Skills) | a skills-only plugin (`chatgpt-edition/`), OpenAI marketplace manifest (`.agents/plugins/marketplace.json`), `agents/openai.yaml`, acceptance tests, and optional project instructions |

A **skill** is a set of written instructions the assistant reads when a task matches its description.
A **plugin** is a package that can hold skills, scripts and hooks. A **hook** is
a small program Claude Code runs at fixed moments, for example each time you send a message.

## Chat edition (claude.ai, no coding)

1. Download the
   [Scout ZIP file](https://github.com/FilmBookBTS/capability-scout/releases/latest/download/capability-scout-claude-ai.zip)
   and keep it as a ZIP; don't unzip it. The link always gives you the newest release. If your Mac
   unzips it for you (Safari can), right-click the `capability-scout` folder and choose **Compress**.
2. In claude.ai, make sure **Code execution and file creation** is on (**Settings**, then
   **Capabilities**; called **Create and edit files** in the newer Settings layout).
3. Click **Plugins** in the sidebar, then **Add**, then **Upload plugin**, and choose the ZIP file.
   If your sidebar still says **Customize**: **Customize**, **Skills**, the **+** button,
   **+ Create skill**, then **Upload a skill**.
4. Make sure the Capability Scout skill is switched on in your skills list.

The ZIP holds the folder `chat-edition/capability-scout` from this repository: the instructions
(`SKILL.md`) and the license. To make it yourself instead, download the repository and compress
that folder.

Scout may not start by itself in claude.ai, even when it is on. If an answer to a real task has no
"Capability plan", ask for it by name: "Use the capability-scout skill for this."

To turn it off, switch it off in your skills list.

The skill was uploaded by hand through **Customize**, then **Skills**, in claude.ai on
2026-12-27. The exact button names, and the **Plugins** steps, come from Anthropic's help page
[Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) (read 2026-12-28); the **Plugins** steps were not followed by hand.
Menu names change.

In claude.ai an Add or Connect card can appear before Scout asks you, and after you skip a
connector Claude may try the same service in the built-in browser. Both are known limitations;
see [LIMITATIONS.md](LIMITATIONS.md#the-chat-edition).

## ChatGPT and Codex edition

### Codex CLI / ChatGPT desktop app (marketplace)

This repository includes `.agents/plugins/marketplace.json` pointing to `./chatgpt-edition`:

```bash
codex plugin marketplace add FilmBookBTS/capability-scout
codex plugin add capability-scout@capability-scout
```

Then restart Codex or the ChatGPT desktop app if open and confirm `Capability Scout` is enabled in **Plugins**.

### ChatGPT personal plugin (`@plugin-creator`)

1. Use `chatgpt-edition/plugin-creator-prompt-short.txt` with `@plugin-creator` and attach
   `chatgpt-edition/skills/capability-scout/SKILL.md` and `chatgpt-edition/acceptance-tests.md`.
2. Optionally paste the short snippet from `chatgpt-edition/project-instructions.md` into your
   ChatGPT project or custom instructions.

## Claude Code plugin

You need Claude Code 2.1.292 or later for the single command.

1. In a terminal, run:

   ```
   claude plugin install capability-scout --marketplace FilmBookBTS/capability-scout
   ```

2. Start a new Claude Code session. The skill and the hook load at startup.

On an older version, use two commands:

```
claude plugin marketplace add FilmBookBTS/capability-scout
claude plugin install capability-scout@capability-scout
```

Inside a Claude Code session, the same commands start with `/plugin` instead of `claude plugin`. The
version numbers come from Anthropic's page
[Publish and distribute a plugin](https://code.claude.com/docs/en/plugins/publish#tell-users-how-to-install)
(read 2026-12-28).

To try it for one session without installing, clone the repository and run
`claude --plugin-dir plugins/capability-scout` from its folder.

### The hook

The hook is on by default. It adds a short reminder to run the skill when a message looks like
substantive work. To turn it off, add this to your Claude Code `settings.json`:

```json
{ "env": { "CAPABILITY_SCOUT_HOOK": "off" } }
```

Exactly what the hook adds and stores: [HOOK.md](HOOK.md).

### Requirements

| Need | Required? | Without it |
|---|---|---|
| macOS, Linux, or WSL | required for the hook and `scout-probe` | native Windows (outside WSL) is not supported in 0.5.0 because state locking uses POSIX `fcntl` and Unix permissions; the skill instructions still work without the hook |
| Claude Code | required for the plugin | use the chat edition or ChatGPT/Codex edition instead |
| `python3` on the PATH | required for the hook and `scout-probe` | the hook and the probe do not run; the skill still works from its instructions |
| Network access to the plugin marketplace | optional | `scout-probe search` finds nothing, so the skill cannot suggest new plugins |

## Files the plugin creates

| File | Created by | When | Safe to delete |
|---|---|---|---|
| `$CLAUDE_PLUGIN_DATA/state/state-*.json` and `state-*.lock` | the hook | first substantive message of a session | yes, when no session is running; expired after 7 days |
| `$CLAUDE_PLUGIN_DATA/state/catalog.json` and `.catalog.lock` (or `<temp folder>/capability-scout-<user id>/...` when `CLAUDE_PLUGIN_DATA` is unset) | `scout-probe search` | first search, refreshed after 6 hours | yes |
| `~/.claude/plugins/plugin-catalog-cache.json` | Claude Code itself, when `scout-probe search` runs `claude plugin list --available --json` | first marketplace search on a machine without this cache | yes; Claude Code rebuilds it. It is Claude Code's own file |
| `~/.claude/plugins/plugin-directory-cache-v2.json` | Claude Code itself, same command | same; seen with Claude Code 2.1.311 | same |

The plugin writes no settings, permissions, plugin records or marketplace entries.

## Uninstall

- Chat edition: in your skills list, open Capability Scout, click **...** next to its switch,
  then **Delete**.
- ChatGPT / Codex edition: disable or remove `capability-scout` in **Plugins**. In Codex, run
  `codex plugin remove capability-scout@capability-scout`, then, to drop the marketplace too,
  `codex plugin marketplace remove capability-scout`.
- Plugin: `claude plugin uninstall capability-scout`. This deletes the plugin's data folder.
  Also delete `<temp folder>/capability-scout-<user id>` if it exists (the probe's cache when run
  from a shell).
