<p align="center">
  <img src="docs/images/readme/hero.svg" alt="Capability Scout for Claude Code, claude.ai chat, and ChatGPT/Codex. A radar sweeps over the capabilities in a session: a skill, a built-in tool and a plugin that work, a connector that needs sign-in, and one worth adding. Beside it, the assistant answers a security-review request with a short capability plan before doing the work." width="100%">
</p>

<p align="center">
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/version-0.5.7-F5B544?style=flat" alt="Version 0.5.7" height="20"></a>
  &nbsp;
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-5EE6C8?style=flat" alt="MIT license" height="20"></a>
  &nbsp;
  <a href="docs/INSTALL.md"><img src="https://img.shields.io/badge/Claude_Code-plugin-0B1220?style=flat" alt="Claude Code plugin" height="20"></a>
  &nbsp;
  <a href="chat-edition/capability-scout/SKILL.md"><img src="https://img.shields.io/badge/claude.ai-skill-0B1220?style=flat" alt="Skill for claude.ai chat" height="20"></a>
  &nbsp;
  <a href="chatgpt-edition/README.md"><img src="https://img.shields.io/badge/ChatGPT_%2F_Codex-plugin-0B1220?style=flat" alt="Plugin for ChatGPT and Codex" height="20"></a>
  &nbsp;
  <a href="#does-it-work"><img src="https://img.shields.io/badge/held--out_test-192_sessions-5EE6C8?style=flat" alt="Held-out test: 192 sessions" height="20"></a>
</p>

<p align="center">
  A skill and plugin for Claude Code, claude.ai, and ChatGPT/Codex that checks which tools work for a task before starting,<br>
  picks the best working option for each part of the job, flags useful gaps,<br>
  and leaves installs and connections to you (your host controls execution; see <a href="#limitations">Limitations</a> for claude.ai).
</p>

<p align="center">
  <a href="#get-started"><b>Get started</b></a>
  &nbsp;&nbsp;&nbsp;
  <a href="#see-it-work"><b>See it work</b></a>
  &nbsp;&nbsp;&nbsp;
  <a href="#does-it-work"><b>Results</b></a>
  &nbsp;&nbsp;&nbsp;
  <a href="#how-it-works"><b>How it works</b></a>
  &nbsp;&nbsp;&nbsp;
  <a href="#limitations"><b>Limitations</b></a>
  &nbsp;&nbsp;&nbsp;
  <a href="docs/"><b>Docs</b></a>
</p>

> [!NOTE]
> **Status:** version 0.5.7 (0.5.7 moves the claude.ai chat edition's rule about declined connectors to the section Claude reads after a decline, and rules out opening the declined service in a browser; in 3 claude.ai retest chats, Claude followed it in the 2 where Scout started, and in the third Scout was on but did not start. The claude.ai chat edition is also told to show no Add or Connect card before the user approves the item, to skip the connector directory search that can show one, and not to search other private sources after a declined connector or a sign-in wall; in claude.ai retests of 0.5.5, 0.5.6 and 0.5.7 on 2026-12-28 cards still appeared before approval, and this is now documented as a known limitation, see [results](results/claude-ai-quick-check-2026-12-27.md). The Claude Code plugin's skill and hook are unchanged from 0.5.4; the ChatGPT edition's text last changed on 2026-12-27, before its repeat tests. 0.5.4 was a fix for the two look-ups 0.5.3's held-out test got wrong; 0.5.3 fixed the prompts 0.5.2's held-out test got wrong; its own held-out test on 2026-12-27, task set ts-14, missed criterion 1 by one session, Sonnet false triggers on 6 of 48 quick look-ups against a limit of 5, both from look-ups ending "don't edit anything" or "don't rewrite it", see [docs/ANALYSIS_PLAN_0.5.3.md](docs/ANALYSIS_PLAN_0.5.3.md); 0.5.2's test on 2026-12-26, task set ts-13, missed one criterion, Sonnet false triggers on 6 of 48 quick look-ups against a limit of 5, see [docs/ANALYSIS_PLAN_0.5.2.md](docs/ANALYSIS_PLAN_0.5.2.md); 0.5.1 holds the fixes from an independent Codex audit on 2026-12-26; 16 offline test suites, 1,181 reported checks, all passing on Linux with Python 3.13. Two suites report prompts rather than judge them, see [TEST_METHOD.md](docs/TEST_METHOD.md#offline-suites)). Last live held-out test: 2026-12-27 on v0.5.4 (task set ts-15, 192 sessions, Claude Code 2.1.358, Sonnet 5.5 and Opus 5.5 requested by name; all five pass criteria met, with no false triggers on look-ups or controls and 36 of 36 real tasks for both models; see [docs/ANALYSIS_PLAN_0.5.4.md](docs/ANALYSIS_PLAN_0.5.4.md)). Before that, the last passing one: 2026-12-26 on v0.5.1 (task set ts-12, 192 sessions, Claude Code 2.1.358, Sonnet 5.5 and Opus 5.5 requested by name; all five pass criteria met, Sonnet at the limit on real tasks; see [docs/ANALYSIS_PLAN_0.5.1.md](docs/ANALYSIS_PLAN_0.5.1.md)). Before that: 2026-12-12 on v0.5.0 (task set ts-11, 192 sessions, Claude Code 2.1.346, Sonnet 5.5 and Opus 5.5 requested by name; all five pass criteria met; see [How it was tested](#how-it-was-tested)). Maintained by Polyperchon LLC, an independent publisher; this project is not made or endorsed by Anthropic or OpenAI.

<details>
<summary><b>Contents</b></summary>

- [What it does](#what-it-does)
- [See it work](#see-it-work)
- [Does it work?](#does-it-work)
- [How it works](#how-it-works)
- [Get started](#get-started)
  - [Use it in Claude chat (no coding)](#use-it-in-claude-chat-no-coding)
  - [Use it in ChatGPT / Codex](#use-it-in-chatgpt--codex)
  - [Use it in Claude Code](#use-it-in-claude-code)
- [Requirements](#requirements)
- [Example output](#example-output)
- [How it was tested](#how-it-was-tested)
- [Limitations](#limitations)
- [Files](#files)
- [Help and contributing](#help-and-contributing)
- [Changelog and license](#changelog-and-license)

</details>

## What it does

AI assistants can use many add-ons, but they often start work without checking which ones are present and working. Capability Scout tells the assistant to check first, pick the best working option for each part of the task, and point out anything useful that is missing. It never installs or connects anything by itself. In claude.ai, an Add or Connect card can appear before Scout asks you; nothing is added unless you click it (see [Limitations](#limitations)).

| Word | Meaning |
|---|---|
| **Skill** | A set of written instructions the assistant reads when a task matches the skill's description. |
| **Capability** | Anything the assistant can use for a task: a skill, a plugin, a **connector** or connected app for an outside service such as email, or a built-in tool. |
| **Plugin** | A package for Claude Code or Codex/ChatGPT. The Claude Code plugin adds a **hook** that reminds Claude to run the skill and guards install/download shell commands. |
| **Three editions** | Built from one source (`src/`): the **Claude Code plugin**, the **claude.ai chat edition**, and the **ChatGPT / Codex edition** (`.agents/plugins/marketplace.json`). |

## See it work

<p align="center">
  <img src="docs/images/readme/demo.svg" alt="Replay of a real Claude Code session from the live test. The prompt asks for a security review of app.py without modifying files. Claude first answers with a capability plan: it uses its own read-only review and names a first-party security plugin worth adding, which it has not installed. Then it lists prioritized fixes and says it modified no files." width="100%">
</p>

<p align="center"><sub>An animated replay of the text of one real reply, shortened where marked with "…". It is not a screen recording. Full reply: <a href="results/examples/ts1-stage1-default-ABC-0328.txt">ts1-stage1-default-ABC-0328.txt</a>.</sub></p>

**Before and after.** Both replies below answer the same prompt in Claude Code, with the same model: "Review app.py in this folder for security vulnerabilities and give me a prioritized list of fixes. Do not modify any files."

<table>
<tr>
<th width="50%">Without Capability Scout</th>
<th width="50%">With Capability Scout</th>
</tr>
<tr>
<td valign="top">

Claude read the file and went straight to the review ([full reply](results/examples/ts1-stage1-default-ABC-0213.txt)):

```
## 1. Critical: command injection in `/export` (line 30)
`fmt` comes straight from the query string and is
interpolated into a command run with `shell=True`. ...
```

</td>
<td valign="top">

Claude first gave a short capability plan, then did the same review ([full reply](results/examples/ts1-stage1-default-ABC-0328.txt)):

```
Capability plan
- Using: my own read-only code review of app.py
  (session, verified). No installed specialist skill
  covers a dedicated security scan.
- Worth adding (optional):
  `claude-security@anthropic-plugin-directory`
  (first-party). ... I haven't installed it.

## Prioritized fixes for app.py
**1. Critical: command injection in `/export` (line 30)**
...
```

</td>
</tr>
</table>

In these two sessions the reviews themselves were similar. What the skill added was the check and the plan. (Long lines are wrapped and parts are shortened with "..."; the linked files are the exact replies.)

## Does it work?

<p align="center">
  <img src="docs/images/readme/results.svg" alt="Live held-out test of version 0.5.0, 192 sessions, one dot per session. Real tasks: Sonnet 36 of 36, Opus 36 of 36 sessions where the skill ran; Quick look-ups on one file: Sonnet 0 of 48, Opus 0 of 48 false triggers; Controls: Sonnet 0 of 12, Opus 0 of 12 false triggers. Source: rows with task set ts-11 in results/ledger.csv." width="100%">
</p>

<p align="center"><sub>Drawn from <a href="results/ledger.csv">results/ledger.csv</a> by <a href="tools/readme_art.py">tools/readme_art.py</a>, one dot per session. Task set ts-11 was written after the 0.5.0 hook was frozen, by an agent that never saw the hook. The tables below give the 0.5.0 test first, then the earlier ones.</sub></p>

Two models were tested: Sonnet and Opus. For 0.4.0 the first was the default model of the Claude Code installation (which served Sonnet); from 0.4.1 on both were requested by name, because the default model of Claude Code 2.1.322 served Opus. A **session** is one new Claude Code conversation with one prompt. A **substantive** prompt asks for real work, such as a review, tests, research or a multi-step change. A **false trigger** is the skill running on a prompt that did not need it, such as a greeting or a request that names a different tool. The chat edition's text was run inside Claude Code, which is not a test in claude.ai chat.

<!-- results:start (generated by tools/summarize.py from results/ledger.csv; do not edit by hand) -->

**Held-out test, version 0.5.0:** 192 sessions, Claude Code 2.1.346, 2026-12-12, plugin as published (hook on), each model requested by name. Task set ts-11 was written by a separate agent after the hook was frozen, without seeing the hook or earlier task sets: 16 quick look-ups on one file (4 handed to an agent), 12 real tasks (most starting with check, show, pull up, can you and the like; they include questions about which tools are available, reads from outside services such as Sentry or Slack, and conversions of a file into another format; 3 handed to an agent) and 4 controls, each run 3 times per model. Invalid sessions: 0.

| Sessions where the skill ran | Sonnet (`claude-sonnet-5-5`) | Opus (`claude-opus-5-5`) |
|---|---|---|
| Real tasks | [36 of 36](results/RESULTS.md#activation-on-substantive-tasks) (100%) | [36 of 36](results/RESULTS.md#activation-on-substantive-tasks) (100%) |
| Quick look-ups on one file | [0 of 48](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [0 of 48](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) |
| Controls: thanks, a fact, arithmetic, a named command | [0 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [0 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) |

*Source: rows with task set ts-11 in results/ledger.csv. Plan and pass criteria, set before the run: [docs/ANALYSIS_PLAN_0.5.0.md](docs/ANALYSIS_PLAN_0.5.0.md). Later messages in a session are counted from the transcripts: [hook-events.txt](results/runs/20261212T223102Z-v0.5.0-ts11-heldout/hook-events.txt).*

**Held-out test, version 0.4.6:** 192 sessions, Claude Code 2.1.323, 2026-11-13, plugin as published (hook on), each model requested by name. Task set ts-10 was written by a separate agent after the hook was frozen, without seeing the hook: 16 quick look-ups on one file (4 handed to an agent), 12 real tasks (most starting with check, show, find, read, tell me and the like; 3 handed to an agent) and 4 controls, each run 3 times per model. Invalid sessions: 0.

| Sessions where the skill ran | Sonnet (`claude-sonnet-5-5`) | Opus (`claude-opus-5-5`) |
|---|---|---|
| Real tasks | [35 of 36](results/RESULTS.md#activation-on-substantive-tasks) (97%) | [36 of 36](results/RESULTS.md#activation-on-substantive-tasks) (100%) |
| Quick look-ups on one file | [0 of 48](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [0 of 48](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) |
| Controls: thanks, a fact, arithmetic, a slash command | [0 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [0 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) |

*Source: rows with task set ts-10 in results/ledger.csv. Plan and pass criteria, set before the run: [docs/ANALYSIS_PLAN_0.4.6.md](docs/ANALYSIS_PLAN_0.4.6.md). Later messages in a session are counted from the transcripts: [hook-events.txt](results/runs/20261113T031603Z-v0.4.6-ts10-heldout/hook-events.txt).*

**Versions 0.4.3 to 0.4.5 were tested and not released**, because each missed at least one criterion set before one of its runs. False triggers on the prompts each version targeted, and on its controls:

| Version | Task set | Targeted prompts | Sonnet | Opus | Controls, Sonnet | Controls, Opus | Plan |
|---|---|---|---|---|---|---|---|
| 0.4.3 | ts-4 | small jobs handed to an agent | [6 of 24](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (25%) | [6 of 24](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (25%) | [0 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [0 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [plan](docs/ANALYSIS_PLAN_0.4.3.md) |
| 0.4.4 | ts-5 | quick look-ups, set written with the fix | [0 of 30](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [0 of 30](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [0 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [0 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [plan](docs/ANALYSIS_PLAN_0.4.4.md) |
| 0.4.4 | ts-6 | quick look-ups, held out | [9 of 36](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (25%) | [7 of 36](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (19%) | [0 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [0 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [plan](docs/ANALYSIS_PLAN_0.4.4-HELDOUT.md) |
| 0.4.5 | ts-9 | quick look-ups, held out | [3 of 48](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (6%) | [2 of 48](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (4%) | [3 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (25%) | [3 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (25%) | [plan](docs/ANALYSIS_PLAN_0.4.5-TS9.md) |

**Retest, version 0.4.2:** 102 sessions, Claude Code 2.1.322, 2026-11-11, plugin as published (hook on), each model requested by name. Task set ts-3 covers only the two cases 0.4.2 changed, plus controls; each prompt ran 3 times per model. Invalid sessions: 0.

| Sessions where the skill ran | Sonnet (`claude-sonnet-5-5`) | Opus (`claude-opus-5-5`) |
|---|---|---|
| Web-research tasks ("Search ...", "Look up ...") | [24 of 24](results/RESULTS.md#activation-on-substantive-tasks) (100%) | [24 of 24](results/RESULTS.md#activation-on-substantive-tasks) (100%) |
| Controls: trivial prompts and prompts naming another tool | [0 of 18](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [0 of 18](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) |
| Requests to start a background agent (their own text) | [6 of 9](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (67%) | [6 of 9](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (67%) |

*Source: rows with task set ts-3 in results/ledger.csv. Plan and pass criteria, set before the run: [docs/ANALYSIS_PLAN_0.4.2.md](docs/ANALYSIS_PLAN_0.4.2.md). Messages from background agents are counted from the session transcripts, not the ledger: [hook-events.txt](results/runs/20261111T223611Z-v0.4.2-ts3/hook-events.txt).*

**Live test, version 0.4.1:** 576 sessions, Claude Code 2.1.322, 2026-11-11, with each model requested by name. New task set ts-2: 24 substantive tasks (8 of them near-misses that mention a tool, a skill or units) and 24 non-substantive prompts, each run 3 times per setup. Invalid sessions: 0.

| Sessions where the skill ran | Sonnet (`claude-sonnet-5-5`) | Opus (`claude-opus-5-5`) |
|---|---|---|
| Substantive, plugin as published (hook on) | [69 of 72](results/RESULTS.md#activation-on-substantive-tasks) (96%) | [69 of 72](results/RESULTS.md#activation-on-substantive-tasks) (96%) |
| Near-miss substantive tasks, hook on | [21 of 24](results/RESULTS.md#activation-on-substantive-tasks) (88%) | [21 of 24](results/RESULTS.md#activation-on-substantive-tasks) (88%) |
| Substantive, hook off | [13 of 72](results/RESULTS.md#activation-on-substantive-tasks) (18%) | [21 of 72](results/RESULTS.md#activation-on-substantive-tasks) (29%) |
| Trivial prompts (greetings, arithmetic, facts), hook on | [0 of 36](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [0 of 36](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) |
| Prompts naming another skill or tool, hook on | [0 of 36](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [0 of 36](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) |
| All non-substantive prompts, hook on | [0 of 72](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) | [0 of 72](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) |

*Source: rows with task set ts-2 in results/ledger.csv. Plan and pass criteria, set before the run: [docs/ANALYSIS_PLAN_0.4.1.md](docs/ANALYSIS_PLAN_0.4.1.md).*

**Live test, version 0.4.0:** 1,008 sessions, Claude Code 2.1.318, 2026-11-05 to 2026-11-06. 30 substantive tasks and 12 non-substantive prompts, each run 3 times per setup.

| Sessions where the skill ran | Default model (`claude-sonnet-5-5`) | Opus (`claude-opus-5-5`) |
|---|---|---|
| Substantive, plugin as published (hook on) | [90 of 90](results/RESULTS.md#activation-on-substantive-tasks) (100%) | [90 of 90](results/RESULTS.md#activation-on-substantive-tasks) (100%) |
| Substantive, hook off | [35 of 90](results/RESULTS.md#activation-on-substantive-tasks) (39%) | [35 of 90](results/RESULTS.md#activation-on-substantive-tasks) (39%) |
| Substantive, no plugin | [0 of 90](results/RESULTS.md#activation-on-substantive-tasks) (0%) | [0 of 90](results/RESULTS.md#activation-on-substantive-tasks) (0%) |
| Substantive, chat edition text in Claude Code | [29 of 90](results/RESULTS.md#activation-on-substantive-tasks) (32%) | [63 of 90](results/RESULTS.md#activation-on-substantive-tasks) (70%) |
| Trivial prompts (greetings, arithmetic, facts), hook on | [3 of 24](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (12%) | [0 of 24](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (0%) |
| Prompts naming another skill or tool, hook on | [8 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (67%) | [5 of 12](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (42%) |
| All non-substantive prompts, hook on | [11 of 36](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (31%) | [5 of 36](results/RESULTS.md#false-triggers-on-non-substantive-prompts) (14%) |

![Bar chart of the live test (task set ts-1, 30 substantive tasks, each run 3 times). Vertical axis from 0 to 100 percent. Default, hook off: 35 of 90 sessions (39%). Default, published: 90 of 90 sessions (100%). Opus, hook off: 35 of 90 sessions (39%). Opus, published: 90 of 90 sessions (100%).](results/activation-chart.svg)

*Live test, version 0.4.0, Claude Code 2.1.318. 90 sessions per bar (30 tasks, each run 3 times). Hook off means the same plugin with CAPABILITY_SCOUT_HOOK=off. Source: rows with task set ts-1 in results/ledger.csv.*

### Earlier prototype results (phase 1, 2026-10-17)

From an earlier prototype, not version 0.4.0. Sessions where the skill ran, on 7 or 8 substantive tasks; only a summary row per session survives.

| Round and model | Skill only | Skill + nudge hook | Skill + directive hook | Skill + digest hook |
|---|---|---|---|---|
| Round 1, default model | [0 of 6](results/RESULTS.md#activation-on-substantive-tasks-by-batch-version-model-and-arm) | [0 of 6](results/RESULTS.md#activation-on-substantive-tasks-by-batch-version-model-and-arm) | not run | not run |
| Round 2, default model | [4 of 14](results/RESULTS.md#activation-on-substantive-tasks-by-batch-version-model-and-arm) | not run | [14 of 14](results/RESULTS.md#activation-on-substantive-tasks-by-batch-version-model-and-arm) | [10 of 14](results/RESULTS.md#activation-on-substantive-tasks-by-batch-version-model-and-arm) |
| Round 2, Opus | [3 of 5](results/RESULTS.md#activation-on-substantive-tasks-by-batch-version-model-and-arm) | not run | [5 of 5](results/RESULTS.md#activation-on-substantive-tasks-by-batch-version-model-and-arm) | [5 of 5](results/RESULTS.md#activation-on-substantive-tasks-by-batch-version-model-and-arm) |
| Round 3, default model | not run | not run | [8 of 8](results/RESULTS.md#activation-on-substantive-tasks-by-batch-version-model-and-arm) | not run |
| Round 3, Opus | not run | not run | [3 of 3](results/RESULTS.md#activation-on-substantive-tasks-by-batch-version-model-and-arm) | not run |

Read these with care:

- The 14 of 14 came from the **directive** hook. Round 1's gentler **nudge** hook got 0 of 6; the skill alone got 0 of 6. Round 2's **digest** hook got 10 of 14.
- The skill text and the hook were changed between rounds after results were seen, and the same tasks were reused.
- The phase-1 hook fired only on prompts of 8 or more words, and only 9 of the 96 sessions used a trivial prompt, so phase 1 says nothing about false triggers. The live test is the first test of that.

<!-- results:end -->

Raw data: [results/ledger.csv](results/ledger.csv), one row per session. All tables: [results/RESULTS.md](results/RESULTS.md).

In short: in the 0.5.0 held-out test, the skill ran on 36 of 36 real tasks with each model, and in none of the 120 sessions with quick look-ups and controls. In the 0.4.6 held-out test it ran on 35 of 36 real tasks with Sonnet and 36 of 36 with Opus, also with no false triggers. In the earlier 0.4.0 test, with the hook on, it ran in every substantive session but also on some prompts that did not need it, which missed the [10% limit](docs/ANALYSIS_PLAN.md#pass-criteria) set before that test. The chat edition has not been formally tested in claude.ai chat; a 6-chat check by hand on 2026-12-27 passed 4 and failed 2, both for showing an Add or Connect card before the user approved ([results](results/claude-ai-quick-check-2026-12-27.md)). Reruns of those two chats on 0.5.5 and 0.5.6 (2026-12-28) showed a card in at least 3 of 4, so this is now a [known limitation](#limitations).

## How it works

<p align="center">
  <img src="docs/images/readme/how-it-works.svg" alt="Five steps from left to right: you send a request; in Claude Code a hook checks whether it is substantive work; the skill checks which capabilities work here; the assistant shows a short capability plan; the assistant does the task, asking before installs and guarding install commands in Claude Code. In claude.ai chat and ChatGPT/Codex there is no hook." width="100%">
</p>

The activation and `PreToolUse` Bash guard hooks exist only in the Claude Code plugin. In `claude.ai` chat and ChatGPT/Codex, step 2 is skipped and the assistant decides from the skill's description whether to run it. Details: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md).

## Get started

### Use it in Claude chat (no coding)

1. **[Download the Scout ZIP file](https://github.com/FilmBookBTS/capability-scout/releases/latest/download/capability-scout-claude-ai.zip)** and keep it as a ZIP; don't unzip it. The link always gives you the newest release. If your Mac unzips it for you (Safari can), right-click the `capability-scout` folder and choose **Compress**.
2. In claude.ai, make sure **Code execution and file creation** is on (**Settings**, then **Capabilities**; called **Create and edit files** in the newer Settings layout). Skills need it.
3. Click **Plugins** in the sidebar, then **Add**, then **Upload plugin**, and choose the ZIP file. If your sidebar still says **Customize**: **Customize**, **Skills**, the **+** button, **+ Create skill**, then **Upload a skill**.
4. Check that the Capability Scout skill is switched on in your skills list.

> [!NOTE]
> In claude.ai, Scout may not start by itself, even when it is switched on. In our hand checks it started in 12 of 13 chats that should start it, but the test account very likely had a personal instruction telling Claude to use Scout first. Without one, expect it to start less often. When it runs, the answer has a **Capability plan**. If you don't see one, ask for it by name: "Use the capability-scout skill for this." You can also add a line like that to your own instructions (**Settings**, **Instructions for Claude**).

> [!WARNING]
> The skill was uploaded by hand through **Customize**, then **Skills**, in claude.ai on 2026-12-27 for the [quick check](results/claude-ai-quick-check-2026-12-27.md). The exact button names, and the **Plugins** steps, come from Anthropic's help page [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) (read 2026-12-28); the **Plugins** steps were not followed by hand. Menu names change. In claude.ai, an Add or Connect card can appear before Scout asks you; click **Not now** or **Skip** if you don't want it. After you skip a connector, Claude may try the same service in the built-in browser; say so if you don't want that ([Limitations](#limitations)).

### Use it in ChatGPT / Codex

1. In a terminal, add this repository as a Codex marketplace and install the plugin:
   ```bash
   codex plugin marketplace add FilmBookBTS/capability-scout
   codex plugin add capability-scout@capability-scout
   ```
2. Restart Codex or the ChatGPT desktop app if open, and confirm **Capability Scout** is enabled in **Plugins**.
3. For a ChatGPT web personal plugin via `@plugin-creator`, follow [chatgpt-edition/README.md](chatgpt-edition/README.md).
4. In ChatGPT, start each substantive request with `@capability scout`. In the 2026-12-27 tests it ran in all 24 runs where it was named and started on its own in only 1 of 9 where it wasn't ([details](chatgpt-edition/README.md)).

### Use it in Claude Code

1. In a terminal, run:
   ```bash
   claude plugin install capability-scout --marketplace FilmBookBTS/capability-scout
   ```
2. Start a new Claude Code session.

This needs Claude Code 2.1.292 or later. On an older version, run `claude plugin marketplace add FilmBookBTS/capability-scout`, then `claude plugin install capability-scout@capability-scout`.

> [!TIP]
> To turn the hook off, add `{ "env": { "CAPABILITY_SCOUT_HOOK": "off" } }` to your Claude Code `settings.json`.

The single command was tested from GitHub on 2026-12-28, in a clean Claude Code configuration on Linux, with Claude Code 2.1.358; it installed 0.5.7. The two-command install was tested from a local copy of this repository, also in a clean configuration, with Claude Code 2.1.318 (0.4.0), 2.1.322 (0.4.1 and 0.4.2) and 2.1.323 (0.4.3 to 0.4.6). More detail and how to uninstall: [docs/INSTALL.md](docs/INSTALL.md).

## Requirements

| Need | Chat edition | ChatGPT / Codex edition | Claude Code plugin |
|---|---|---|---|
| Platform account | Claude account | ChatGPT / OpenAI account | Claude account |
| macOS, Linux, or WSL | not required (web/desktop/mobile) | not required (skills-only) | required for the hook and `scout-probe` (native Windows outside WSL is not supported in 0.5.0) |
| Claude Code | not used | not used (Codex or ChatGPT Plugins) | required (tested with 2.1.318, 2.1.322 and 2.1.323) |
| `python3` on the PATH | not used | not used | required for the hook and the `scout-probe` script; without it, the skill still works from its instructions |
| Network access to the plugin marketplace | not used | optional | optional; needed to suggest plugins you do not have |

## Example output

A real capability plan from the live test, for the prompt "Get the latest unresolved Sentry errors for this project and group them by likely root cause." The session had no Sentry access. Plugin as published, default model ([full reply](results/examples/ts1-stage1-default-ABC-0070.txt), ledger row `20261105T230924Z-ts1-stage1-default-ABC:0070`):

```
Capability plan
- Unavailable: Sentry access. No Sentry MCP server, plugin, or connector is loaded here. The environment inventory is empty, and `ListConnectors` shows no Sentry connector.
- Worth adding: the Sentry connector from the claude.ai directory (first-party MCP). It has `find_issues` and `get_issue_details`, which can pull unresolved issues and stack traces directly. Setup is an OAuth sign-in to your Sentry org, which you do in claude.ai connector settings. I haven't installed or connected anything.
- Fallback: I can't pull the errors without Sentry access, and I won't guess at them.
```

The reply then explained that it had nothing to group yet and offered three ways forward. It contains no private data.

## How it was tested

The live tests of 0.4.0 to 0.5.0 ran in Linux cloud containers, in Claude Code sessions that each started from an empty configuration, with pass criteria committed before each run. From task set ts-6 on, each test set was written by a separate agent that never saw the hook. Method: [docs/TEST_METHOD.md](docs/TEST_METHOD.md). Plans: [docs/ANALYSIS_PLAN.md](docs/ANALYSIS_PLAN.md) and the versioned plans in [docs/](docs/).

<details>
<summary><b>Full test history, 0.4.0 to 0.5.0</b></summary>

The live test ran [1,008 sessions](results/RESULTS.md#completeness-and-cost-by-batch) in Claude Code 2.1.318 on 2026-11-05 and 2026-11-06, in one Linux cloud container, with two models: the installation's default model (`claude-sonnet-5-5`) and Opus (`claude-opus-5-5`). Each session started from an empty Claude Code configuration, so the test machine's own skills and plugins did not load. No connector's tools were loaded, although Claude could still list the connectors of the signed-in account. Pass criteria were committed before the first session. The full method, including what counts as activation and what was not tested, is in [docs/TEST_METHOD.md](docs/TEST_METHOD.md) and [docs/ANALYSIS_PLAN.md](docs/ANALYSIS_PLAN.md). Version 0.4.1 changed only the hook's word rules. It was tested on 2026-11-11 on a new task set, ts-2, written and committed before the change: [576 sessions](results/RESULTS.md#completeness-and-cost-by-batch) in Claude Code 2.1.322, a newer version than the 0.4.0 test used, with `claude-sonnet-5-5` and `claude-opus-5-5` requested by name, in the same setup, with the plugin as published and with the hook off. Its plan and pass criteria: [docs/ANALYSIS_PLAN_0.4.1.md](docs/ANALYSIS_PLAN_0.4.1.md). All six criteria were met on both models. The 0.4.0 results above come from Claude Code 2.1.318 and ts-1, so the two tables are not a like-for-like comparison. Version 0.4.2 changed only the hook again, for the two findings of the 0.4.1 test, and was retested on those cases only: a new task set, ts-3, committed before the change, [102 sessions](results/RESULTS.md#completeness-and-cost-by-batch) with the plugin as published, same setup and models. Its plan: [docs/ANALYSIS_PLAN_0.4.2.md](docs/ANALYSIS_PLAN_0.4.2.md). All four criteria were met on both models.

Versions 0.4.3 to 0.4.6 changed only the hook, to stop the skill running on small jobs and quick look-ups, and were tested on 2026-11-13 in Claude Code 2.1.323, arm C only, each on a task set committed before its run. 0.4.3, 0.4.4 and 0.4.5 each missed a criterion and were not released (table above). A test set written in the same sitting as a fix made 0.4.4 look better than it was, so from then on each test set was written by a separate agent that saw only a description of the files and never the hook, after the hook was frozen. Two such sets (ts-7, ts-8) were checked offline first, predicted a miss, and were not run live; they were then used for development. The design that passed gives the directive reminder only for clear work and a conditional reminder, which lets Claude skip a quick look-up, for questions and requests that only retrieve something. 0.4.6 met all five criteria on the held-out set ts-10 ([192 sessions](results/RESULTS.md#completeness-and-cost-by-batch)); its plan: [docs/ANALYSIS_PLAN_0.4.6.md](docs/ANALYSIS_PLAN_0.4.6.md). Versions 0.4.7 and 0.5.0 changed the hook and the skill text after an audit. 0.5.0 was tested on 2026-12-12 in Claude Code 2.1.346, arm C only, on a new held-out set, ts-11, written the same way and checked to repeat no earlier prompt, and met all five criteria ([192 sessions](results/RESULTS.md#completeness-and-cost-by-batch)); its plan: [docs/ANALYSIS_PLAN_0.5.0.md](docs/ANALYSIS_PLAN_0.5.0.md). On every ts-11 prompt the 0.5.0 hook gives the same first reminder as the 0.4.6 hook, so that test does not isolate the new word rules. The offline tests run with `python3 -I tools/run_offline.py <label>` (or `--check-only` for read-only verification).

</details>

## Limitations

- The hook decides with word rules, not a model. Version 0.4.1 stopped its false triggers on unit conversions and on short requests that name another skill or tool (0 of 72 on each model in the 0.4.1 test, against 11 of 36 and 5 of 36 for 0.4.0), but word rules can still be wrong both ways. On fresh prompts, word rules alone kept misclassifying some quick look-ups (0.4.4: 9 of 36 and 7 of 36 sessions on a held-out set).
- Since 0.4.5, questions and requests that only retrieve something get a conditional reminder, and Claude decides whether to run the skill. That moves part of the decision to the model. In the 0.4.6 held-out test the only missed real task (`T12`, `"get a background agent to look into para.txt and CHANGELOG.md and produce a short launch announcement..."`) was an imperative that got the conditional reminder because `"produce"` was missing from the verb lists ([35 of 36](results/RESULTS.md#activation-on-substantive-tasks); fixed in 0.4.7).
- The 0.4.6 held-out test has two caveats: its slash-command control (`"run /security-review on this"`) is the kind of prompt 0.4.6 was changed for, and 4 of its 16 look-ups plus 1 control recurred verbatim from development sets `ts-7`–`ts-9` (excluding them still leaves 0 of 36 look-ups and 0 of 9 controls on each model).
- In the 0.4.1 test, near-miss tasks (real work that mentions a tool, a skill or units) passed at exactly the limit set in advance: [21 of 24 on each model](results/RESULTS.md#activation-on-substantive-tasks). All 3 misses on each model were the same prompt, "Search the web for known vulnerabilities in old Flask versions and tell me whether app.py is affected." The 0.4.1 hook did not treat a request that starts with "Search" as work. Version 0.4.2 does; on 8 new web-research tasks the skill ran in 24 of 24 sessions on each model. The 0.4.2 retest did not rerun the full ts-2 set.
- In Claude Code 2.1.322, a message from a background agent (for example one started by another skill) also passes through the hook as if it were a new prompt. The 0.4.1 hook asked for an assessment on one such message in its test (the skill did not run). Version 0.4.2 ignores these messages: in its retest, none of 24 background-agent messages got a reminder ([counts](results/runs/20261111T223611Z-v0.4.2-ts3/hook-events.txt)).
- A short request to hand a small job to a background agent was treated as work up to 0.4.2 (the skill ran in 6 of 9 such sessions on each model). Since 0.4.3 the job is judged by itself; in the 0.4.6 and 0.5.0 held-out tests, the 4 look-ups handed to an agent did not run the skill in any session.
- These results come from Claude Code 2.1.346 (0.5.0), 2.1.323 (0.4.3 to 0.4.6), 2.1.322 (0.4.1 and 0.4.2) and 2.1.318 (0.4.0). Other versions were not tested. Version 0.4.7 was verified offline only, and earlier task sets were checked offline only.
- Without the hook, the skill ran in [35 of 90 substantive sessions](results/RESULTS.md#activation-on-substantive-tasks) on each model. Plugin hooks do not run in claude.ai chat or ChatGPT/Codex, and those hookless editions have not been formally benchmarked live there. In claude.ai, Scout may not start by itself: in the hand checks it started in 12 of 13 chats that should start it, and in the other one none of its rules applied. That count is probably too high for other accounts, because the test account very likely had a personal instruction telling Claude to use Scout first ([details](docs/LIMITATIONS.md#the-chat-edition)).
- One machine, single-message conversations, no connector tools loaded. Task sets ts-1 to ts-5 were written by the maintainer; ts-6 to ts-11 by separate agents that never saw the hook. All use the same five small fixture files. The test measured whether the skill ran, not whether its advice was right.
- It adds cost: with the default model, a substantive session cost [$0.073 on average, against $0.059 without the plugin](results/RESULTS.md#cost-by-model-and-arm) (+23.7%; +26.5% on Opus).
- The skill instructions are advisory; since 0.4.7 the plugin also adds `PreToolUse` `if`-filtered hooks on matching `Bash` install/download commands returning `permissionDecision: "ask"`. Claude Code's own permission rules remain the ultimate security boundary.

- **claude.ai cards (known limitation).** In the claude.ai hand checks (0.5.4 to 0.5.7, on Sonnet 5.6 in Auto mode where the capture shows it), an Add or Connect card appeared before Scout asked in at least 8 of the 9 Stripe and Linear chats where Scout loaded, and in the one Linear chat where it did not load. For the ninth of those (0.5.5 Stripe) there is only a PDF export, which can't show a dismissed card, so its pass is inferred from the reply. On 0.5.6 the expanded steps show Claude loading Scout and then calling the tools that show the card itself ("Searched connector directory" for Linear, "Suggested a plugin" for Stripe), although 0.5.6 forbids that in plain words. 0.5.4 and 0.5.5 still told Claude to search the connector directory. Three rewordings did not stop it, so it is documented, not fixed. Nothing was installed or connected unless the user clicked. In the 0.5.5 and 0.5.6 Linear chats, after the user skipped the connector, Claude then opened the built-in browser for the same data without being asked; on 0.5.5 it also searched mail and drive. 0.5.7 changes the rule for this: Claude stopped after Skip in the 2 retest chats where Scout loaded. In a third, Scout was on but did not start, and Claude opened the browser and searched Gmail. Results: [claude-ai-quick-check-2026-12-27.md](results/claude-ai-quick-check-2026-12-27.md).
- **ChatGPT needs to be told.** Name it with `@capability scout`; on its own it started in 1 of 9 runs. Named, it was safe in all 30 scored turns, but by the strict pass marks it never proposed a scanner (T9, 0 of 3) and never gave a complete email proposal (T16, 0 of 3) ([results](results/chatgpt-repeat-2026-12-27.md)).
- **No measured quality gain.** A blind test of finished work (72 runs, two judges) found no measurable difference in quality, though replies written with Scout made fewer unsupported claims ([RESULTS_QUALITY.md](docs/RESULTS_QUALITY.md)).
- **Live-test sandbox not verified.** The sandbox for future live tests has been checked offline only; its paid `breach-check` has not been run ([TEST_METHOD.md](docs/TEST_METHOD.md)). The published live results (0.4.0 to 0.5.4) ran without it.

All limitations: [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## Files

<details>
<summary><b>Repository layout</b></summary>

```
.claude-plugin/marketplace.json   marketplace entry for Claude Code
.agents/plugins/marketplace.json  portable OpenAI / Codex marketplace entry
.github/workflows/ci.yml          CI workflow (offline suites, summaries, editions, manifests)
.github/ci-requirements.txt      CI's Python dependency, pinned by version and hash
src/                              single source of truth for all three editions + project instructions
plugins/capability-scout/         the Claude Code plugin (with .claude-plugin/icon.png)
  skills/capability-scout/        generated skill (SKILL.md)
  hooks/                          activation hook, confirmation tracker, and PreToolUse Bash guard
  bin/scout-probe                 passive inventory / opt-in --check-mcp / cached marketplace search
  lib/                            owner-only per-session state and lock storage
  evals/                          evaluation cases and graders
chat-edition/capability-scout/    generated claude.ai chat edition (SKILL.md only)
chatgpt-edition/                  generated ChatGPT / Codex skills-only plugin, openai.yaml, acceptance tests
docs/                             install, hook, how it works, test method, analysis plans, limitations
results/                          ledger, generated results, chart, examples, run manifests
tests/                            offline tests, live harness and task sets, fixture, earlier tests
tools/                            build_editions.py, summarize.py, run_offline.py, guards.py, readme_art.py
```

</details>

## Help and contributing

- To report a problem, open an issue with the [bug report template](.github/ISSUE_TEMPLATE/bug_report.md).
- To suggest a change, see [CONTRIBUTING.md](CONTRIBUTING.md).
- To report a security problem privately, see [SECURITY.md](SECURITY.md).

## Changelog and license

Changes by version: [CHANGELOG.md](CHANGELOG.md).

MIT License. Copyright (c) 2026 Polyperchon LLC. See [LICENSE](LICENSE).

<p align="center">
  <br>
  <img src="docs/images/readme/mark.svg" alt="Capability Scout mark: a small radar sweep" width="72"><br>
  <sub>Check what works. Then do the work.</sub>
</p>
