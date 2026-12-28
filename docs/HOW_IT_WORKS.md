# How Capability Scout works

![Five steps from left to right: you send a request; Claude Code's hook checks whether it is substantive work; the skill checks which capabilities work here; Claude shows a short capability plan; then Claude does the task, installing nothing without approval.](images/how-it-works.svg)

A **capability** is anything Claude can use for a task: a skill, a plugin, a connector to an
outside service such as email or an issue tracker, or a built-in tool. Capability Scout is a
skill that makes Claude check which capabilities actually work in the current conversation
before it starts substantive work.

## The skill

The instructions are in `SKILL.md`, built from the shared text in [`src/`](../src/) by
`tools/build_editions.py`: one copy for Claude Code
([`plugins/capability-scout/skills/capability-scout/SKILL.md`](../plugins/capability-scout/skills/capability-scout/SKILL.md)),
one for claude.ai chat
([`chat-edition/capability-scout/SKILL.md`](../chat-edition/capability-scout/SKILL.md)) and one for
ChatGPT and Codex
([`chatgpt-edition/skills/capability-scout/SKILL.md`](../chatgpt-edition/skills/capability-scout/SKILL.md)).
The skill's description tells Claude when to use it: before a review, an audit, tests, debugging,
research, writing, a multi-step build, work that needs an outside service, or a question about
which tools exist. It says to skip quick questions and small edits.

When it runs, it has five steps:

1. **Inventory.** List what is available, from the cheapest source first: the session's own tool
   and skill list, then (in Claude Code) the `scout-probe` script, then account-level lists when
   those tools exist. Something that is installed but failing, for example a connector that
   needs sign-in, counts as unavailable.
2. **Select.** Split the task into parts and pick one capability for each part. Prefer what is
   verified to work, then correctness, least access, well-known sources, and lower cost.
3. **Marketplace check.** Search for a missing or clearly better capability only when a part of
   the task has nothing that works, or when the task is a review, audit, test or security job or
   names a specific product. Recommend at most three, or nothing.
4. **Approval boundary.** Never install, enable, connect, download, change settings, or take an
   outward-facing action (post, push, publish, delete, spend) without the user approving that
   specific item. Approval has two steps: propose one named item with its source, purpose, access
   and effects; act only after the user confirms that item.
5. **Report, then work.** Show a capability plan of five lines or fewer, then do the task. The
   claude.ai chat edition differs here: when it recommends adding something it is told to send
   only the plan and ask first; otherwise it does the task and opens its final answer with the
   plan. In claude.ai tests, Claude often showed an Add or Connect card before asking anyway; see
   [LIMITATIONS.md](LIMITATIONS.md#the-chat-edition).

## The Claude Code plugin

The plugin adds two things the chat edition does not have.

- **`scout-probe`** ([`plugins/capability-scout/bin/scout-probe`](../plugins/capability-scout/bin/scout-probe))
  is a read-only script. `scout-probe inventory` passively lists installed plugins and skills
  without starting MCP servers. Pass `--check-mcp` to also run `claude mcp list` (which briefly
  starts approved local stdio MCP servers to check connectivity). `scout-probe search <terms>`
  searches the plugin marketplace and marks returned descriptions as untrusted data. It installs
  and changes no settings.
- **The activation and approval-guard hook** ([`plugins/capability-scout/hooks/scout-activate`](../plugins/capability-scout/hooks/scout-activate))
  runs on three Claude Code events: `UserPromptSubmit` adds a reminder to run the skill when a
  message looks like substantive work (plus an approval reminder when a message asks to install or
  connect something); `PostToolUse` on `Skill` confirms when the skill ran; and `PreToolUse` on
  `Bash` (filtered by Claude Code's native `if` rules) returns `permissionDecision: "ask"` before
  plugin, MCP, or package install/download commands. It is on by default from version 0.4.0. What
  it adds and stores, word for word: [HOOK.md](HOOK.md).

The hook decides with word rules, not a model. It can be wrong in both directions; known cases
are in [HOOK.md](HOOK.md) and the test results.

## The chat edition

The chat edition is the same method as instructions only: no script and no hook. In chat, the
skill runs only when Claude decides from the skill's description that the task fits. It uses the
chat's own tools for the inventory, such as the lists of skills and connectors, when they exist.
