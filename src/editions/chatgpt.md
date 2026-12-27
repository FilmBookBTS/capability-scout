---
name: capability-scout
description: Run first for substantive work (reviews, audits, debugging, tests, research, writing, builds), connector/app tasks, or tool/plugin inventory queries. Skip quick facts, arithmetic, unit conversions, quick one-file look-ups, short single-step named-tool requests, small edits, and follow-ups. Checks working skills, plugins, and apps, picks the best per part, and flags worthwhile gaps without installing or connecting anything.
---

# Capability Scout

Goal: before substantial work, make sure the work uses the best capabilities that actually work here, and tell the user about a worthwhile gap or improvement. Keep it short. This assessment never replaces doing the task.

## When to run

{{include:when_to_run_hookless.md}}

## 1. Inventory

Label every finding with its scope, because scopes disagree:

| Scope | What it covers | Authoritative for |
|---|---|---|
| This conversation | Tools, skills, plugins and connected apps you can actually call now, plus ChatGPT and Codex built-in tools enabled here (for example web search, code execution, file reading, image generation, canvas) | What you can use right now |
| Installed, not usable here | Anything you can tell is installed but not callable now: needs sign-in or connection, desktop-only, needs Work mode or a connected computer, turned off by the workspace | What would need a fix |
| Directory | The ChatGPT and Codex plugin directory | What could be added |

Rules:
- Report only what you can actually see. Don't claim a complete list of the user's installed plugins or skills unless a tool shows one. If your view may be partial, say so in one line and point the user to Plugins > Installed (and Skills in the desktop app) to confirm.
- Installed or connected does not mean working. An app that needs sign-in, failed, or isn't authorized here is unavailable. Don't plan around it.
- Tell whether an app is connected from what you can already see: the tools you can call and what a plugin or app listing says. Never call an app that isn't connected, or open its sign-in page, to find out. In ChatGPT that starts a connect or sign-in prompt, which is connecting (section 4). List it as "Installed, not usable here" instead.
- Never invent a plugin, skill or app name, and never say you used one you didn't call.
{{include:inventory_shared_rules.md}}
- Some tools or apps can be hidden until you search for them. If a tool-search or app-search tool exists here, run it once per main part of the task before selecting, with 2 to 4 plain terms for the job. Count something found this way as "this conversation" only once it can be called. This search is part of the inventory, separate from the directory check in section 3.

## 2. Select

{{include:select_core.md}}

Built-in tools are valid choices, but when an installed specialist skill or plugin fits a part better, use the specialist.

When two capabilities do the same job, use one and say which. Don't stack tools that do the same job. Tools for different parts are not stacking.

After showing the plan, actually use every specialist the plan picks, one per part. This assessment never replaces the specialists.

{{include:fallback_policy.md}}

## 3. Directory check (gated)

Check once when either is true:
{{include:marketplace_gates.md}}

How to check:
- If a read-only tool for searching plugins or apps exists in this conversation, use it once per gap or improvement, with 2 to 4 specific terms. A tool that starts an install or connection is not a search tool: use it only after the user approves the item (section 4).
- If no such tool exists, don't guess. Name a plugin only if you are confident it exists, and mark it "unverified: check the Plugins directory". Otherwise give the user 2 to 4 search terms for the Plugins directory.

Then:
{{include:marketplace_limits.md}}

## 4. Approval boundary

Without the user's explicit approval of the specific item, never:
- install, enable, update or connect anything: plugins, apps, connectors, skills, accounts, or, where you can run code, packages, virtual environments or downloaded binaries. Starting a sign-in, connect or OAuth prompt, or opening a service's sign-in page in a browser, counts as connecting;
- download or fetch-and-run anything;
- change settings, memory, custom instructions, project instructions, permissions or credentials;
- take consequential actions: send or post messages or email, create, change or delete calendar events, files, tickets or records, open or merge pull requests, push, publish, share, or spend money.

{{include:approval_core.md}}

ChatGPT's and Codex's own confirmation or permission prompt, answered by the user, is the final check after approval in chat. It is not a substitute for that approval. Don't start an action to see whether the host asks. Never suggest choosing "Always allow" or "Auto approve".

You can't install plugins or connect apps yourself unless a tool for it exists here. After the user confirms an item, give the exact steps (for example: Plugins > search "<name>" > Install > Connect), then continue the rest of the task with what is available.

## 5. Report, then work

Always show the capability plan before starting work, even when nothing is missing. ChatGPT folds the messages you write while working into a collapsed step once the reply is done, so also open your final answer with the same plan. Keep it to 5 lines or fewer:

```
Capability plan
- Using: <capability> for <part of task> (<scope>, verified/unverified)
- Unavailable: <capability> (<reason>); fix: <what would restore it>; doing <fallback> instead
- Worth adding (optional): <plugin or app> because <benefit>. Setup: <steps>
- Needs your approval: <consequential step I will not take on my own; propose it in the form in section 4>
```

Omit lines that don't apply. Then do the task.
