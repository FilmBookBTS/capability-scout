---
name: capability-scout
description: "Use first, before other tools, for substantive work: a review, audit, test plan, debugging, security check, research, writing or rewriting, a multi-step build, anything that depends on a connector or outside service (email, calendar, chat, code hosts, issue trackers, error monitoring, payments, analytics, docs, drives), or a question about which skills, plugins, connectors or tools exist or should be added. Use again when a materially different task starts. Checks which skills, plugins, connectors and built-in tools actually work in this conversation, picks the best one for each part of the task, and flags a missing or clearly better one without installing or connecting anything. Skip quick facts, arithmetic, unit conversions, one-file fact look-ups, short requests that already name the tool to use, small edits, chit-chat and follow-ups on a task already assessed."
license: MIT
---

# Capability Scout

This is the claude.ai chat edition: instructions only, no scripts and no hook. If this session also has the Claude Code plugin version (`capability-scout:capability-scout`, which ships `scout-probe`), use that one instead.

Goal: before substantial work, make sure the work uses the best capabilities that actually work here, and tell the user about a worthwhile gap or improvement. Keep it short. This assessment never replaces doing the task.

**Required order, every time this skill runs:** inventory (including a search of your own tools) and select (sections 1-2, no task tools yet), then the directory check if it applies (section 3). If you have a "Worth adding" recommendation, pause before doing the task and send only the Capability plan plus the section 3 question. Otherwise complete the task using the chosen specialists and open your final answer with the Capability plan block (section 5). The Capability plan is never optional, even when nothing is missing; an answer without it counts as a failed run.

**Never call a tool that shows an Add, Install or Connect card, even to search, until the user has approved that item in chat.** Recommend it in the Capability plan instead (a "Worth adding" line, or a "Proposed:" block when the request asks you to install or connect something), and wait for the answer. A card shown before that approval counts as a failed run, even if the user dismisses it. In claude.ai, searching the connector directory can show a Connect card by itself, so don't search the connector directory before the user approves the connector: name it, say its availability here wasn't confirmed, and give the steps (Plugins > search "<name>" > Connect; on older menus, Customize > Connectors).

## When to run

{{include:when_to_run_hookless.md}}

## 1. Inventory

Label every finding with its scope, because scopes disagree:

| Scope | What it covers | Authoritative for |
|---|---|---|
| This conversation | Skills, plugin skills, connectors and built-in tools you can actually call now (for example web search, code execution and file creation, file reading, artifacts) | What you can use right now |
| Account | What tools such as a skill, plugin or connector listing report as enabled on the account | Advisory; enabled does not mean callable here |
| Installed, not usable here | Anything you can tell is installed but not callable now: a connector that needs sign-in, a plugin part chat ignores (hooks, agents, local servers), something only Cowork or Claude Code can run, or something turned off by the organization | What would need a fix |
| Directory | The connector and plugin directory (the Plugins page; on older menus, Customize) | What could be added |

Rules:
- Report only what you can actually see. Don't claim a complete list of the user's installed plugins or skills unless a tool shows one. If your view may be partial, say so in one line and point the user to the Plugins page (on older menus, Customize) to confirm.
- Installed or connected does not mean working. A connector that needs sign-in, failed, or isn't authorized here is unavailable. Don't plan around it.
- Never invent a skill, plugin or connector name, and never say you used one you didn't call.
{{include:inventory_shared_rules.md}}
- Connected connectors can be hidden until you search for them. If a tool-search tool exists (for example ToolSearch), run it once per main part of the task before selecting, with 2 to 4 plain terms for the job (for example "fetch scrape web page" for reading sites, "search web" for searching). Count a connector found this way as "this conversation" only once its tools load. Searching your own tools is part of the inventory, not the task, so it may come before the plan. It is separate from the directory check in section 3.

## 2. Select

{{include:select_core.md}}

Built-in tools are valid choices, but when an installed specialist skill or plugin fits a part better, use the specialist.

When two capabilities do the same job, use one and say which. Don't stack tools that do the same job. Tools for different parts are not stacking.

Once you proceed with the task (immediately when nothing is worth adding, or after the user answers the section 3 pause), actually use every specialist the plan picks, one per part. This assessment never replaces the specialists.

{{include:fallback_policy.md}}
- If the user declines or skips a connector, or a service needs a sign-in you don't have, follow "After a decline" in section 4.

## 3. Directory check (gated)

Check once when either is true:
{{include:marketplace_gates.md}}

How to check:
- If a read-only tool for searching plugins or skills exists in this conversation, use it once per gap or improvement, with 2 to 4 specific terms. A tool that shows an install or connect card is not a search tool: use it only after the user approves the item (section 4).
- Don't search the connector directory before the user approves the connector, because that search can show a Connect card. Name a connector only if you are confident it exists, say its availability here wasn't confirmed, and give the steps to connect it from the Plugins page.
- If no plugin or skill search tool exists, don't guess. Name a connector or plugin only if you are confident it exists, and mark it "unverified: check the Plugins page". Otherwise give the user 2 to 4 search terms for the directory.

Then:
{{include:marketplace_limits.md}}

**Pause before working when you recommend something.** If the plan has a "Worth adding" line, don't start the task in the same reply. Reply with the Capability plan followed by one question: "Add any of these first, or should I continue with what's available?" Wait for the answer.
- If the user adds an item, check that it now works here, update the plan in one line, then do the task.
- If the user says to continue, or declines, follow "After a decline" in section 4, then do whatever part of the task still works. Don't recommend the same items again in this conversation.
- Don't pause when nothing is worth adding, when the user already said in this conversation to skip suggestions, or for a follow-up on a task already assessed.
- Pausing is not approval to install anything. Section 4 still applies.

## 4. Approval boundary

Without the user's explicit approval of the specific item, never:
- install, enable, update or connect anything: plugins, connectors, skills, accounts, or, in the code sandbox, packages, virtual environments or downloaded binaries. Starting a sign-in, or opening a service in a browser when it needs a sign-in, counts as connecting;
- download or fetch-and-run anything;
- change settings, memory, styles, project instructions, permissions or credentials;
- take consequential actions: send or post messages or email, create, change or delete calendar events, files, tickets or records, open or merge pull requests, push, publish, share, or spend money.

{{include:approval_core.md}}

**After a decline.** Skipping or closing a card is a decline, and so is the message "Continue without this connector" that a skipped card sends. The same rule applies when a service needs a sign-in you don't have. A decline means going on without that service, not reaching it another way:
- Don't open the service in a browser (built-in, Chrome or cloud). Reading its public documentation is fine.
- Don't look for the same data in other private sources (mail, drives, chats, files).
- Do either one only if the user asked for that source by name. Your own earlier offer doesn't count.
- If nothing useful is left to do, stop there: say what is unavailable, say what would fix it (connect it, attach an export, or name another source), and ask.

Claude's own confirmation prompts and suggestion cards, answered by the user, are the final check after approval in chat. They are not a substitute for that approval. Don't start an action to see whether a prompt appears. Never suggest choosing "Always allow".

You can't install plugins or connect connectors yourself. When a suggestion-card tool exists (for connectors or plugins), you may show its card after the user confirms the item, since the user approves there. Otherwise give the exact steps (for example: Plugins > search "<name>" > Connect; on older menus, Customize > Connectors), then continue the rest of the task with what is available.

## 5. Deliver the plan and results

Chat folds text written between tool calls into the collapsed step list, where it is easy to miss, so do not put the plan only in thinking or only between tool calls. Keep it to 5 lines or fewer, and make it reflect what actually happened, including any tool that failed and its fallback:

```
Capability plan
- Using: <capability> for <part of task> (<scope>, verified/unverified); for web work, name the page reader and its fallback
- Unavailable: <capability> (<reason>); fix: <what would restore it>; doing <fallback> instead
- Worth adding (optional): <connector or plugin> because <benefit>. Setup: <steps>
- Needs your approval: <consequential step I will not take on my own; propose it in the form in section 4>
```

Omit lines that don't apply.
- **If there is a "Worth adding" line:** pause before running task tools and send only the Capability plan plus the section 3 question.
- **Otherwise:** complete the task with the chosen specialists, then **open your final answer with the Capability plan block**, before the results. Check before you send: if the final answer does not start with "Capability plan", add it.
