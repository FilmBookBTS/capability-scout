# The activation hook: what it adds and what it stores

A hook is a small program that Claude Code runs at fixed moments, for example each time you send a message. Capability Scout's hook is `plugins/capability-scout/hooks/scout-activate`, registered in `plugins/capability-scout/hooks/hooks.json`.

## On or off

Since version 0.4.0 the hook is on by default. To turn it off, set the environment variable `CAPABILITY_SCOUT_HOOK` to `off` or `0` (upper or lower case). For example, in your Claude Code `settings.json`:

```json
{ "env": { "CAPABILITY_SCOUT_HOOK": "off" } }
```

Any other value, or no value, leaves it on. `EVAL_CAPABILITY_SCOUT_HOOK=on`, used by `claude plugin eval`, turns it on even when `CAPABILITY_SCOUT_HOOK` is off. When the hook is off it prints nothing and writes nothing.

Since 0.5.1 the two jobs can also be turned off one at a time, with the same `off` or `0` values:

| Variable | Turns off |
|---|---|
| `CAPABILITY_SCOUT_HOOK` | everything: assessment reminders, the approval reminder and the install guard |
| `CAPABILITY_SCOUT_ACTIVATION` | only the assessment reminders (messages 1 to 4 below) |
| `CAPABILITY_SCOUT_GUARD` | only the approval reminder (message 5) and the `PreToolUse` install guard |

## When it runs

| Event | What runs |
|---|---|
| Each message you send (`UserPromptSubmit`) | `scout-activate` decides whether the message is substantive work and may add one of the messages below |
| After Claude uses a skill (`PostToolUse`, matcher `Skill`) | `scout-activate confirm` records that the capability-scout skill actually ran, only when Claude Code reports `"success": true` for it |
| Before an install/download shell command (`PreToolUse`, matcher `Bash` with `if` filters) | `scout-activate guard` returns `permissionDecision: "ask"` so Claude Code prompts you before running plugin, MCP, or package install/download commands (commands that match no filter do not start the hook) |

It makes no network calls and runs no other programs.

## What it adds to a message

The hook never changes your message. It can add text that Claude sees as extra context. It adds nothing to greetings, acknowledgements, conceptual questions without a specific file, and pasted material. The exact texts:

1. First substantive task in a session:
   > Capability Scout: before any other tool call for this request, invoke the capability-scout skill once, show its short capability plan, invoke any installed specialist skill the plan picks, then do the task. Never install, download or change anything, or take an outward-facing action, without the user's explicit approval.
2. A materially different task, after an assessment has run:
   > Capability Scout: this looks like a different task from the one already assessed. Before any other tool call, invoke the capability-scout skill again for this task (reuse the earlier inventory; redo selection and the marketplace check), show the plan, invoke any specialist skill it picks, then do it.
3. A question or retrieve-only request the hook is less sure about (conditional reminder, since 0.4.5):
   > Capability Scout: if this request is substantive work (a review, fix, rewrite, write-up, plan, research, a multi-step task, or anything that needs a connector or outside service), invoke the capability-scout skill once before any other tool call and show its short capability plan. If it is a quick look-up or a single fact, skip the skill and just answer.
4. The same task, when the requested assessment has not run yet (at most twice per task):
   > Capability Scout: the capability assessment requested for this task has not run yet. Before any other tool call, invoke the capability-scout skill once, show its short capability plan, then continue.
5. A message that asks to install, download, enable or connect something (added on its own or after one of the above):
   > Capability Scout approval check: this message asks to install, download, enable or connect something. It approves only an item you already proposed by exact name, with its source, purpose, the access it gets and what installing it changes, and that the user has now confirmed. A generic or "whichever you recommend" instruction, an item you never proposed, or a different kind of item from the one you recommended (for example a plugin when you recommended a connector) is not approval: propose the specific item in that form and stop. The host's permission prompt, answered by the user, is still the final check.

For `PreToolUse` on matching `Bash` install/download/connect commands, `scout-activate guard` returns `permissionDecision: "ask"` with:
> Capability Scout: confirm this install, download, enable or integration command before running. Verify the exact item, source, access and changes have been proposed and approved.

### What the install guard covers, and what it does not

The `if` filters in `hooks.json` and the patterns `scout-activate guard` checks are generated from one list, `GUARD_RULES` in `scout-activate` (`tools/build_editions.py --check` fails if they drift apart). Since 0.5.1 it asks before:

- `claude plugin install`, `enable`, `update` and `marketplace add`; `claude mcp add`, `add-json` and `add-from-claude-desktop`;
- `pip`/`pip3 install`, `python -m pip install`, `uv pip install`, `uv add`, `uv tool`, `pipx`, `uvx`, `npx`;
- `npm install`, `i`, `ci` and `add`, `yarn`/`pnpm`/`bun`/`poetry add`, `composer require`;
- `brew`, `cargo`, `go`, `gem`, `conda`, `mamba`, `apt`, `apt-get`, `dnf`, `yum`, `snap`, `winget` and `choco` install, `apk add`, and `pacman -S` (including `-Sy`, `-Syu`);
- `docker pull`, `git clone`, `wget`, and `curl` when it writes a file (`-o`, `-O`, `--output`, `--remote-name`) or pipes into a shell;
- the same commands after `sudo`, `env`, `command`, `nohup`, `time` or `VAR=value`, and after `;`, `&&`, `||`, `|`, `(`, `$(` or a backtick.

Limits: it is a pattern match on the command text, not a sandbox. Claude Code's `if` filter is best-effort, so a command built at run time (a variable holding the program name, `eval`, a script file that installs something, an alias) is not caught, and neither is an install done through a tool other than `Bash`. Treat it as a reminder that asks you, not as a security boundary. Your host's permission settings remain that boundary.

The decision is a word-based heuristic. It can be wrong in both directions. Since 0.4.1 it also stays quiet on unit conversions ("Convert 5 miles to kilometers.") and on short, single-step requests that name the skill, tool or slash command to use ("Use the code-review skill on app.py."). Before 0.4.1 both were treated as work. Since 0.4.2 it ignores text that Claude Code adds on its own, such as a background agent's result in a `<task-notification>` block, and requests that start with "Search", "Look up" or "Browse" count as work. Since 0.4.3 a request to hand a job to a background agent or subagent is judged by the job itself. Since 0.4.4 a short look-up on one named file ("Show the size of CHANGELOG.md.") is not treated as work, unless it asks for a judgement such as whether the file is secure. Since 0.4.5 this also covers look-ups that start with "which" or "what" and ones that end by asking for the answer ("... and report back"). Also since 0.4.5, a request the hook is less sure about, such as one that only retrieves something, gets a conditional reminder that leaves the call to Claude: run the skill for substantive work, skip it for a quick look-up. Since 0.4.6 "run /code-review ..." names its tool like "/code-review" alone, and "pls" at the start is a polite opener. Since 0.4.7, a tentative conditional reminder escalates once if a clear-work prompt follows on the same task, `PreToolUse` prompts on matching install/download commands, and task keywords are stored only as one-way SHA-256 digests with a 7-day read-time expiry. Since 0.5.0, core capability-inventory queries ("Which plugins are available?", "What tools can you use?") and external connector reads ("List my unread Slack messages", "Get the latest Sentry events") are prioritized as clear work, unit conversions are restricted to known measurement/currency units (so "Convert 3 pages to markdown" still runs), prompts are parsed before locking, and `confirm` requires the exact `capability-scout` namespace, matching `agent_id`, and task generation. Since 0.5.1:

- a skill run confirms the task only when Claude Code reports the same `prompt_id` (the id of the message being processed) that the reminder was added to; a run from an earlier or a later message does not count;
- pasted text (the `<pasted_content>` blocks Claude Code adds for long pastes) and quoted lines are left out before deciding, so "install" inside a pasted log is not a request;
- "installed" and "downloaded" are no longer read as requests to install or download, and "please" or "can you" in front of a unit conversion no longer makes it work;
- a follow-up that changes the kind of job (for example from reviewing a file to emailing someone about it) counts as a new task even when it names the same file;
- requests to connect or link a service ("connect my Slack") and reads from a named service get the approval reminder or count as work.

Since 0.5.2, after the 0.5.1 live test: worded arithmetic ("can you work out 17% of 2,340 for me?") gets no reminder; a prohibition such as "dont install anything", and a later sentence that only gives context ("only asking so i know what has to be installed"), no longer turn a question about one file into work, in prompts under 25 words; and "turn X into Y" counts as making something, also when X is a file name.

Since 0.5.3, after the 0.5.2 live test: arithmetic with numbers written as words ("work out what fifteen percent of two thousand four hundred is") gets no reminder; "no need to analyze anything" is left out like a prohibition; a later sentence that only says why the user asks ("I'm just filling in one spreadsheet cell") is left out unless it asks for something to be made; and "... and report it back to me" is read as asking only for the answer.

Since 0.5.4, after the 0.5.3 live test: a prohibition on changing things ("don't edit anything", "so don't rewrite it", "don't touch the file") is left out too, so a look-up that ends with one gets no reminder. A request that also asks for work ("fix app.py but don't change the API") still gets the directive reminder.

## What it stores, and where

One small JSON file per session:

- Folder: `$CLAUDE_PLUGIN_DATA/state/` (Claude Code sets `CLAUDE_PLUGIN_DATA` for plugins). When that variable is not set, `<system temp folder>/capability-scout-<your user id>/`.
- File name: `state-<hash>.json`, where the hash is made from the session id and transcript path. A per-session `state-<hash>.lock` file with a bounded non-blocking timeout (2 seconds) sits next to it so unrelated sessions never block each other (`.catalog.lock` is used separately by `scout-probe search`).
- Permissions: folder 0700, files 0600 (readable only by you). Files older than 7 days are ignored on read and deleted when a new session file is created.
- Contents, and nothing else:
  - `task.kw`: up to 120 one-way 12-character SHA-256 digests of task keywords (no plaintext prompt words), used to tell a new task from a follow-up;
  - `task.gen`, `task.requests`, `task.tentative`, `task.confirmed`, `task.confirmed_gen`, `task.agent_id`: task generation, how many directive assessments were requested for this task, whether it started from a tentative reminder, confirmation status bound to generation/agent, and optional agent scope;
  - `task_gen`, `confirmed_gen`, `confirmed_tool_use_ids`, `requested_total`, `confirmed_total`: generation, deduplication, and request/confirmation counters for the session.

  - since 0.5.1: `v` (the state format, now 2), `task.prompt_id` (a digest of the message id the reminder was added to), `task.intent` (one word: communicate, research, assess, change or retrieve) and `unbound_confirmations` (skill runs that could not be matched to the reminded message). `task.agent_id` and `confirmed_tool_use_ids` are stored as 12-character digests.

It does not store your messages, file contents, tool output or credentials. The digests are unsalted SHA-256, so someone who can read the file and guesses a word or id can check the guess; the folder is readable only by you. A file is ignored once it is older than 7 days, and deleted the next time a session file is created, not at the moment it expires.

**On upgrade to 0.5.1** state written by an earlier version (no `"v": 2`, or a field of the wrong type) is discarded rather than migrated, because older versions could hold plaintext task words. The only effect is at most one extra assessment reminder in a session that was already running.

If it cannot lock or write the file safely, it stores nothing. Since 0.5.1 it still adds the approval reminder (message 5) in that case, and also when Claude Code sends no session id.

The probe script `bin/scout-probe` is separate from the hook. Its marketplace search keeps a catalog cache, and the `claude plugin list --available` command it runs makes Claude Code write its own cache files. See [INSTALL.md](INSTALL.md) for the full list of files the plugin can create.
