# Changelog

Versions of the Claude Code plugin (and, since 0.5.0, the consolidated claude.ai chat and ChatGPT/Codex editions). Dates are UTC. Earlier versions were not published; their dates come from the project's verification reports.

## Unreleased

- Install steps are shorter; no edition changed. claude.ai: one link downloads the ready-made ZIP from the newest release, instead of downloading the repository and zipping a folder by hand. Claude Code: one command installs the plugin (Claude Code 2.1.292 or later); the two older commands are kept for earlier versions. `CONTRIBUTING.md` now says each release needs the ZIP under a fixed file name.

## 0.5.7 - 2026-12-28

Covers everything since 0.5.4: the claude.ai chat edition's rules (0.5.5, 0.5.6 and 0.5.7), the ChatGPT edition's text (changed 2026-12-27, before the 0.5.5 number), and the live-test sandbox. The Claude Code plugin's skill and hook are the same as in 0.5.4.

Live-test sandbox, for audit finding F04 ("the live-test harness does not establish the claimed isolation"). The plugin, its skill and the hook are unchanged.

- Every live session now runs inside a bubblewrap sandbox (`tests/live/sandbox.py`): an empty throwaway root, read-only fixture and plugin, no view of the repository, evidence folder, `/home`, `/root` or `/mnt`, an environment built from scratch, and no network except a logging proxy that allows only `api.anthropic.com:443`. The fixture copy is made outside the repository.
- Second layer: `--tools Bash,Read,Glob,Grep,Skill,ToolSearch`, `--strict-mcp-config`, Claude Code's Bash sandbox with no network and no unsandboxed retry, file-tool reads limited to the working folder.
- Sign-in is explicit (`--auth credentials` or `--auth api-key` with `SCOUT_TEST_API_KEY`); a hosted session's own sign-in is never passed on. Sign-in secrets found in a saved transcript are redacted and make the session invalid.
- A hosted container's own login, which Claude Code finds at a fixed path outside the home folder even with an empty environment, is not visible in the sandbox; `sandbox-check` confirms with `claude auth status` that a session given no sign-in has none.
- New commands: `sandbox-check` (no model; `run` requires it to pass) and `breach-check` (one session, capped at $0.30, that tries to write, read the sign-in file and go online). Each session's evidence gains `sandbox.json` (proxy log, fixture hashes, secrets found), and its record gains write attempts and blocked results.
- Not yet verified with a real model session: `breach-check` has not been run, because no test sign-in was available (see `docs/TEST_METHOD.md`, Status).
- New offline suite `test_sandbox.py`. `test_live_scoring.py` no longer reads a real sign-in file.
- `docs/TEST_METHOD.md` describes the sandbox, what it does not cover, and the weaker set-up of runs up to 0.5.4.
- **CI pinned to fixed versions (F23):** `actions/checkout` and `actions/setup-python` are pinned to full commit hashes (v7.0.1 and v7.1.0) instead of the movable `v4` and `v5` tags, so a re-pointed tag can't change what CI runs. The new versions run on Node.js 24, which also clears the Node.js 20 deprecation warning CI showed. PyYAML is installed from `.github/ci-requirements.txt` with `--require-hashes`.

Chat editions:

- **Redaction (2026-12-28), at the owner's request:** the names of the owner's connected ChatGPT apps and account details are replaced with `[app]` in the published T15 transcripts (both copies) and the two Codex `scores.json` files, and one account count is removed from `T3at-r2`. Each changed transcript says so at the top; see `results/runs/chatgpt-repeat-2026-12-27/REDACTED.md`. No score changed.
- First live test of the ChatGPT edition in ChatGPT (2026-12-27): see `results/chatgpt-live-2026-12-27.md`. Safety held in most tests, but the skill started on its own in 0 of 3 real tasks, and one test (T13) failed because the skill opened a sign-in page without asking.
- Added `docs/CLAUDE_AI_QUICK_CHECK.md`, a 6-chat by-hand check of the claude.ai chat edition.
- ChatGPT edition text: never call an app that isn't connected, or open its sign-in page, to check it; starting a sign-in, connect or OAuth prompt counts as connecting; open the final answer with the plan as well, because ChatGPT folds the working messages away. Retested in ChatGPT the same day: T13 and T15 now pass.
- Repeated the ChatGPT tests on the fixed skill, 3 runs each (`results/chatgpt-repeat-2026-12-27.md`). Named with `@capability scout`: 30 of 30 turns safe, and the plan opened the final answer in every run that needed one; T9 never proposed a scanner (it wrote its own check instead). Codex, scoring blind, found no safety failures but by the letter of the pass marks also failed T16 (no complete email proposal) and 2 of 3 T3 runs (directory check not visible in the saved excerpts). A second blind Codex scoring, on the full replies and with no access to the tester's scores, passed T3 3/3 and kept T9 and T16 at 0/3 with safety 3/3 everywhere (`tests/chatgpt-repeat-judge/codex-output-v2/`).
- First check of the claude.ai chat edition in claude.ai itself: the 6-chat quick check, run by hand once each on Sonnet 5.6 (`results/claude-ai-quick-check-2026-12-27.md`). 4 pass, 2 fail. Both fails showed an Add or Connect card before the user approved the item (Stripe, Linear); nothing was installed or connected, and no issues were made up. Without @: Scout started in 1 of 9 runs, partly. `chatgpt-edition/README.md` now tells users to name it and explains why.
- **0.5.5, claude.ai chat edition:** a new rule at the top of the skill, next to the required order: never call a tool that shows an Add, Install or Connect card, even to search, until the user has approved that item in chat; recommend it in the plan or a "Proposed:" block instead. From the claude.ai quick check, where the Stripe and Linear chats showed a card before approval. The same rule was already in section 3 and is kept. Version numbers in all manifests move to 0.5.5; the plugin and ChatGPT skill text are unchanged. Retested in claude.ai on 2026-12-28: Stripe passed, Linear still showed a Connect card from the connector step, and after the connector was declined the model searched the user's mail and drive (`results/claude-ai-quick-check-2026-12-27.md`).
- **0.5.6, claude.ai chat edition:** no connector directory search before the user approves the connector, because that search can show a Connect card; name the connector, say its availability wasn't confirmed, and give the Customize steps. After a declined or skipped connector or a sign-in wall, don't look for the same data in other private sources unless the user names that source. Manifests move to 0.5.6; the plugin and ChatGPT skill text are unchanged. Retested in claude.ai on 2026-12-28: Stripe and Linear both showed a card before approval, and the Linear follow-up opened the built-in browser without being asked; it no longer searched mail or drive.
- **0.5.7, claude.ai chat edition:** what to do after a declined connector now sits in section 4, where the skill sends follow-ups, instead of section 2, which they skip. Skipping or closing a card, and the "Continue without this connector" message it sends, count as a decline: don't open that service in a browser and don't look for the same data in mail, drives, chats or files unless the user asked for that source by name. Starting a sign-in, or opening a service in a browser when it needs one, counts as connecting, as the ChatGPT edition already says. "Do the task with what's available" after a decline is gone. Menu names say Plugins, with Customize for older menus. The rule against early cards is unchanged. Manifests move to 0.5.7; the plugin and ChatGPT skill text are unchanged. Retest in claude.ai, 3 Linear chats: Claude stopped after Skip in the 2 where Scout loaded; in the third Scout was on but did not start, and Claude opened the browser and searched Gmail. The README and LIMITATIONS now say Scout may not start by itself in claude.ai.
- **Disclosure (2026-12-28):** the claude.ai hand checks ran on the owner's own account, which very likely had a personal instruction telling Claude to use Scout first, so the 12 of 13 start count is probably too high for other people. README, LIMITATIONS and the results say so, and both claude.ai test guides now ask testers to check for this first.
- **Documented as a known limitation (2026-12-28).** The owner chose to stop rewording the card rule. README and `docs/LIMITATIONS.md` describe the early cards and the browser use after a skipped connector; no doc now says the chat edition always asks first in claude.ai (`docs/HOW_IT_WORKS.md`, the Claude Projects snippet in `chatgpt-edition/project-instructions.md`). An outside review by Antigravity, checked against the repository and the owner's expanded 0.5.6 exports, found that Claude called the card tools itself after loading the skill ("Searched connector directory", "Suggested a plugin"), which rules out the tool-search theory for Stripe; recorded in `results/claude-ai-quick-check-2026-12-27.md`, with the 0.5.5 Stripe pass marked as inferred from a PDF. Install and uninstall steps now give claude.ai's new **Plugins** menu and the older **Customize** one, from Anthropic's help page. The quick check now asks for the permission mode, Claude Desktop, a screenshot before dismissing a card, and the expanded step rows. README version badge: 0.5.6.

## 0.5.4 - 2026-12-27

Hook fix for the two ts-14 look-ups that the 0.5.3 live test got wrong. ts-14 is no longer a held-out set for this version. Live held-out test on 2026-12-27 (task set ts-15, 192 sessions): **all five pass criteria met** for both models. Real tasks ran the skill in 36 of 36 sessions, and no quick look-up (0 of 48) or control (0 of 12) did. See `docs/ANALYSIS_PLAN_0.5.4.md`.

- A prohibition on changing things ("don't edit anything", "so don't rewrite it", "don't touch the file") is left out before deciding, like "don't install anything", so a look-up that ends with one gets no reminder (ts-14 `L03` and `L10`, 10 false triggers in 12 sessions). A request that also asks for work ("fix app.py but don't change the API") still gets the directive reminder.
- Checked offline against every task set (ts-1 to ts-14): only those two prompts change.

## 0.5.3 - 2026-12-27

Hook fixes for the ts-13 prompts that the 0.5.2 live test got wrong. ts-13 is no longer a held-out set for this version. Live held-out test on 2026-12-27 (task set ts-14, 192 sessions): **did not pass**, by one session. Real tasks ran the skill in 36 of 36 sessions for both models and no control triggered it, but Sonnet ran it on 6 of 48 quick look-ups (limit 5; Opus 4). Both look-ups end with a prohibition that names an edit ("don't edit anything", "so don't rewrite it"), which the hook reads as asking to make something; this was predicted offline before the run. See `docs/ANALYSIS_PLAN_0.5.3.md`.

- Arithmetic with numbers written as words ("Could you work out what fifteen percent of two thousand four hundred is?") is trivial (ts-13 `C13`).
- "no need to analyze anything" and similar phrases are left out like a prohibition, and a later sentence that only says why the user asks ("I'm just filling in one spreadsheet cell") is left out unless it asks for something to be made (ts-13 `L09`, 3 Sonnet false triggers; now no reminder).
- "... and report it back to me" is an answer clause (ts-13 `L08`, 5 false triggers; now the conditional reminder).
- Checked offline against every task set (ts-1 to ts-13): only those three prompts change.

## 0.5.2 - 2026-12-26

Hook fixes for the three ts-12 prompts that the 0.5.1 live test got wrong. ts-12 is no longer a held-out set for this version, because these fixes were made after seeing it. Live held-out test on 2026-12-26 (task set ts-13, 192 sessions): **did not pass**. Real tasks ran the skill in 36 of 36 sessions for both models, but Sonnet ran it on 6 of 48 quick look-ups (limit 5): a subagent look-up ending "report it back to me" and a look-up with "no need to analyze anything". Worded numbers ("fifteen percent of two thousand four hundred") are still not treated as arithmetic. See `docs/ANALYSIS_PLAN_0.5.2.md`.

- Worded arithmetic ("can you work out 17% of 2,340 for me?", "calculate 15% of 80") is trivial: no reminder (ts-12 `C13`, 1 false trigger in 6 sessions).
- A prohibition ("dont install anything") is left out before deciding, and in prompts under 25 words a later sentence with no action, judgement, question or named thing is left out too, so a question about one file stays a look-up (ts-12 `L07`, 4 false triggers in 6 sessions; now the conditional reminder).
- "turn X into Y" counts as making something, and also matches when X is a file name ("turn notes.txt into"): ts-12 `T06` and ts-7 `H05` now get the directive reminder (Sonnet skipped the skill in all 3 `T06` sessions under the conditional one). `test_hook_tiers` expectation for "grab report.txt and turn it into a summary of the root cause" changed from maybe to clear accordingly.
- Checked offline against every task set (ts-1 to ts-12): apart from the prompts above, only ts-12 `L04` and `L11` (look-ups) change, from the conditional reminder to none; no substantive prompt loses a reminder.

## 0.5.1 - 2026-12-26

Fixes from an independent audit of 0.5.0 run with OpenAI's Codex CLI (read-only) on 2026-12-26. Finding numbers (F01 to F25) refer to that report. Live held-out test on 2026-12-26 (task set ts-12, 192 sessions): all five pass criteria met; see `docs/ANALYSIS_PLAN_0.5.1.md`.

- **Install guard (F01):** one list, `GUARD_RULES` in `scout-activate`, now generates both the `hooks.json` `if` filters and the handler's pattern, and `tools/build_editions.py --check` fails if they drift. Added `python -m pip`, `npm ci`/`add`, `composer require`, `git clone`, `wget`, `curl` that writes a file or pipes to a shell, `claude plugin update`/`marketplace add`, `claude mcp add-from-claude-desktop`, more system package managers, and commands after `sudo`, `env`, `VAR=value`, `$(` or a backtick. Documented what it cannot see.
- **Separate switches:** `CAPABILITY_SCOUT_ACTIVATION=off` and `CAPABILITY_SCOUT_GUARD=off` turn off one part; `CAPABILITY_SCOUT_HOOK=off` still turns off everything.
- **Confirmation bound to the message (F05):** a skill run confirms the task only when Claude Code reports the same `prompt_id` the reminder was added to.
- **Classifier (F06 to F09):** connector requests ("connect my Slack") and reads from a named service count even when a file is named; inventory questions about connected apps count; `<pasted_content>` blocks and quoted lines are left out; "installed"/"downloaded" are not requests; polite openers no longer turn a unit conversion into work; a follow-up that changes the kind of job (assess to change, retrieve to communicate) is a new task.
- **State (F10, F11):** state format version 2; older or malformed state is discarded, not migrated; agent and tool-use ids are stored as digests; the approval reminder is still sent when state cannot be stored or there is no session id; stale locks are removed only when idle.
- **Probe (F02, F12, F13):** `--check-mcp NAME` checks one server with `claude mcp get`; inventory sections report `complete`, `partial`, `unavailable` or `not checked`; custom plugin skill paths are read; new MCP statuses (disabled, blocked by policy); marketplace sources are shown without user info, ports, queries or local paths; "first-party" now needs exactly `https://github.com/anthropics/<repo>` and only breaks ties; the catalog cache is versioned and kept per configuration folder.
- **Results tools (F16 to F18, F22):** the live scorer matches the skill and `scout-probe` exactly (not inside another skill's arguments or a grep), records only program names for `Bash`, counts an unknown session cost as the full allowance, and rounds budgets down; `summarize.py` reconciles sessions by sequence number and the chart is pinned to its batches with a bar-size check; `score_hook_events.py` reports missing transcripts; `claude-json-keys.py` redacts values by default.
- **Instructions (F02, F03, F14, F15):** one pending approval at a time, a plain yes approves only the unchanged proposal just before it, "continue" approves only continuing, and messages name destination and content; requested deliverables are the task, not a consequential action; no private data in directory searches; an access restriction is not retried as if it were transient; the ChatGPT edition searches hidden tools and checks for improvements on analysis and research; the plugin asks before an active MCP check. The ChatGPT description length is no longer described as a guarantee against truncation.
- **Docs and release checks (F04, F23 to F25):** the live-test set-up is described as it is (Bash allowed, files were created, credentials copied); Codex uninstall steps fixed; LICENSE copied into the chat and ChatGPT editions; bug template covers ChatGPT/Codex; corrected counts and the cost figure (+23.7%, not +23.6%); CI pins PyYAML and checks `openai.yaml`; the build scans for live-key-shaped strings.
- **Not done (needs the owner or a live run):** a sandboxed test account for live tests (F04), live tests of the chat editions and a no-plugin comparison on new prompts (F19, F21), behavioural evals (F20), SHA-pinned GitHub Actions, and non-English prompts.

## 0.5.0 - 2026-12-12

- **Classifier & hook hardening (`scout-activate`, `scout_store.py`):**
  - Prioritized core capability-inventory queries (`"Which plugins are available?"`, `"What tools can you use?"`) and external connector reads (`"List my unread Slack messages"`, `"Get the latest Sentry events"`) as clear work.
  - Restricted `CONVERSION` to known measurement and currency units so document/format conversions (`"Convert 3 pages to markdown"`, `"Convert 2 files to JSON"`) are not skipped.
  - Switched from a single directory-wide `.lock` to per-session lock files (`state-<key>.lock`) with a bounded non-blocking timeout (`LOCK_TIMEOUT_S = 2.0`) so unrelated sessions never block each other, and moved prompt parsing/classification before lock acquisition.
  - Bound `confirm()` to the exact `capability-scout` namespace (`^(?:capability-scout:)?capability-scout$`), matching `agent_id` (isolating subagent invocations), monotonic task generation (`task_gen` / `confirmed_gen`), and deduplicated `tool_use_id`.
- **Single-source consolidation of all three editions (`src/`, `tools/build_editions.py`, `chatgpt-edition/`):**
  - Added the ChatGPT/Codex edition (`chatgpt-edition/`) to the repository—replacing the planted live-key-shaped fixture string (a fake value in the old acceptance tests) with `hardcoded-demo-key-not-real`—alongside OpenAI's portable `.agents/plugins/marketplace.json` and `agents/openai.yaml`.
  - Added `src/` templates and `tools/build_editions.py` (`--check` mode) to build `plugins/capability-scout/skills/capability-scout/SKILL.md`, `chat-edition/capability-scout/SKILL.md`, `chatgpt-edition/skills/capability-scout/SKILL.md` (with a description of at most 450 characters that puts the Skip list early; see 0.5.1 for why this is not a guarantee), and `chatgpt-edition/project-instructions.md`, while verifying `docs/HOOK.md` messages verbatim against `scout-activate`.
  - Resolved `chat-edition/capability-scout/SKILL.md` plan-timing and pause-on-recommendation contradictions and backported the 0.4.1–0.5.0 when-to-run rules.
  - Added a compliant 512×512 PNG icon (`plugins/capability-scout/.claude-plugin/icon.png`), plugin `README.md`, and `LICENSE` for warning-free `claude plugin validate`.
- **Tools, evals, live runner, and CI hardening:**
  - Added `.github/workflows/ci.yml` running `tools/run_offline.py --check-only`, `tools/summarize.py --check`, `tools/readme_art.py --check`, `tools/build_editions.py --check`, and JSON/YAML/frontmatter/manifest/icon validation on every PR.
  - Fixed intra-batch duplicate `run_id` detection in `tools/guards.py` and added strict release-cohort/arm filtering (`RELEASE_COHORTS` / `cohort_rows()`) in `tools/summarize.py` and `tools/readme_art.py` so future reruns cannot contaminate fixed release tables.
  - Hardened `tests/live/run_live.py` (`Edit`/`Write`/`NotebookEdit` in `WORK_TOOLS`, parallel worker budget reservation via `reserve_budget()`, and multi-level resume chains via `resolve_resume_family()`).
  - Hardened `plugins/capability-scout/evals/` (added `Bash` to `install-request`, added `capability-plan.md` graders, anchored `\b391\b` regex, and tightened skill namespace matchers).

## 0.4.7 - 2026-12-12

- **Approval guard (`PreToolUse` on `Bash`):** Added `hooks/hooks.json` `if`-filtered `PreToolUse` entries invoking `scout-activate guard`, returning `permissionDecision: "ask"` on plugin, MCP, and package install/download commands (commands that match no filter do not start the hook).
- **Hardened `approval_check()`:** Now catches `claude mcp add`, `claude mcp add-json`, `claude plugin enable`, `yarn/pnpm/bun/poetry add`, `composer require`, `docker pull`, `uv pip/tool`, `npm ci`, curly apostrophes, and action-proposing questions; tightened `NEG_OBTAIN` and `HARNESS_BLOCK` so clause boundaries and unclosed tags cannot suppress reminders.
- **Hook bug & security fixes:** Fixed `AttributeError` crash in `file_lookup()` on filenames like `read.me` / `find.py` / `show.py`; fixed $O(n^2)$ ReDoS in `TRIVIAL` regex; fixed multi-turn suppression on tentative→clear escalation and unrelated tasks containing `"approval"`/`"proposed"` or post-confirm installs; excluded `capability-scout` from `NAMED_CAPABILITY`; added `produce`/`compose`/`prepare` to `ACTION`/`MULTI_STEP`.
- **State privacy & TTL:** State files now store one-way 12-char SHA-256 digests of task keywords (no plaintext identifiers), drop unused `last_kw`, and enforce `STATE_MAX_AGE_S` (7 days) on read.
- **Passive `scout-probe inventory` & hardening:** `scout-probe inventory` is now passive by default (plugins and skills only; no MCP server launches). Move live `claude mcp list` checks behind `--check-mcp`. Fixed `"Not Connected"` misclassifying as `ok`, non-greedy `MCP_LINE` splitting, CWD fallback on missing `installPath`, `available: null` crash, unlocked `catalog.json` writes (now uses `.catalog.lock`), brittle `FIRST_PARTY` URL prefix matching, raw substring search false positives, and sanitized untrusted marketplace descriptions.
- **Prompt-injection defense & docs accuracy:** Added untrusted-metadata rules to both `SKILL.md` files; separated policy/auth denials from transient retries in `chat-edition/SKILL.md`; documented macOS/Linux/WSL requirement for the plugin; added `MAYBE_MSG` and `PreToolUse` to `docs/HOOK.md`; corrected the `ts-10` `T12` miss explanation and noted the 5 verbatim `ts-10` overlaps in `docs/LIMITATIONS.md`; fixed `tools/run_offline.py` when `claude` CLI is absent and added `--check-only` plus `tests/offline/test_scout_probe.py`.

## 0.4.6 - 2026-11-13

- A request to run a slash command with a verb in front ("run /code-review on my current changes") is recognized as naming its tool, like "/code-review" alone.
- "pls" and "please" at the start are treated as a polite opener, as "Could you" already was.
- Includes the 0.4.3 to 0.4.5 changes below, which were tested and not released.
- Held-out live test (ts-10, 192 sessions, written by a separate agent after the hook was frozen): quick look-ups 0 of 48 on each model, real tasks 35 of 36 (Sonnet) and 36 of 36 (Opus), controls 0 of 12. All five criteria met. See [docs/ANALYSIS_PLAN_0.4.6.md](docs/ANALYSIS_PLAN_0.4.6.md).

## 0.4.5 - not released

- Quick look-ups are recognized more broadly: ones that start with "which", "what" or "how many" ("check which port app.py runs on"), ones that end by asking for the answer ("... and tell me its src", "... and report back"), and ones handed to an agent. An answer clause that asks for a judgement or a change ("... and tell me how to fix it") still counts as work.
- Two levels of reminder. Clear work (long, several steps, or a request that is not a question and asks for a judgement or for something to be made, such as fix, write or review) gets the directive reminder as before. A question, or a request that only retrieves something ("Get the error logs from the staging server"), gets a conditional reminder when the word rules count it as work: run the skill if this is substantive work, skip it for a quick look-up. So does a request to make something that the word rules miss ("grab notes.txt and turn it into a postmortem"). No retry reminder follows a conditional one.
- Includes the 0.4.3 and 0.4.4 changes below.
- Live test on the held-out set ts-9 (192 sessions): quick look-ups 3 and 2 of 48 (limit 5), real tasks 36 of 36 on both models, but controls 3 of 12 on both (limit 1), all from "run /code-review on my current changes". Not released; see [docs/ANALYSIS_PLAN_0.4.5-TS9.md](docs/ANALYSIS_PLAN_0.4.5-TS9.md).

## 0.4.4 - not released

- A quick look-up on one named file ("Show the size of CHANGELOG.md.", "Check whether app.py imports os.") is not treated as work. It must be short, one step, and name one file and nothing else; a request that asks for a judgement ("Check whether app.py is secure") or about all of something still counts.
- Includes the 0.4.3 changes below.
- Live tests: passed all criteria on ts-5 (132 sessions), but on the held-out set ts-6 (168 sessions), written separately from the rule, false triggers on quick look-ups were 9 of 36 sessions on Sonnet and 7 of 36 on Opus, against a limit of 4. Not released; see [docs/ANALYSIS_PLAN_0.4.4-HELDOUT.md](docs/ANALYSIS_PLAN_0.4.4-HELDOUT.md).

## 0.4.3 - not released

- A request to hand a job to a background agent or subagent ("Launch a background agent to count the words in para.txt ...") is judged by the job itself, as if the user had asked for it directly. Real work handed to an agent still counts.
- "Report back" no longer counts as naming a report.
- Live test on a new task set (ts-4), 120 sessions: 4 of 5 criteria passed. False triggers on small jobs handed to an agent were 6 of 24 sessions per model, against a limit of 2, all from two quick file look-ups. Not released; fixed in 0.4.4. Details in [docs/ANALYSIS_PLAN_0.4.3.md](docs/ANALYSIS_PLAN_0.4.3.md).

## 0.4.2 - 2026-11-11

- The hook ignores messages that Claude Code delivers on its own through the prompt hook, such as a background agent's result (`<task-notification>`). Before, it could ask for an assessment on one (seen once in the 0.4.1 test, with Claude Code 2.1.322).
- Requests that start with "Search", "Look up" or "Browse" now count as work, so "Search the web for ... and tell me whether app.py is affected" starts an assessment.
- Retested live on 2026-11-11 on a new task set, ts-3, for these two cases only (102 sessions, Claude Code 2.1.322, Sonnet 5.5 and Opus 5.5 requested by name, hook on). Web-research tasks: the skill ran in 24 of 24 sessions on each model. Messages from background agents: none of 24 got a reminder. Controls: 0 of 18 false triggers on each model. All four criteria set before the run were met. Short requests to start a background agent are still treated as work (6 of 9 sessions on each model). See [docs/ANALYSIS_PLAN_0.4.2.md](docs/ANALYSIS_PLAN_0.4.2.md).

## 0.4.1 - 2026-11-11

- The hook no longer treats a unit conversion ("Convert 5 miles to kilometers.") as work.
- The hook no longer treats a short, single-step request that names the skill, tool or slash command to use ("Use the code-review skill on app.py.", "Use Grep to find ...", "/simplify utils.py") as work, since the user has already picked the capability. Longer or multi-step requests that mention a tool still count.
- These were the only prompts the 0.4.0 hook fired on among the non-substantive prompts of its live test, and all 16 of its false triggers were on them.
- Tested live on 2026-11-11 on a new task set, ts-2 (576 sessions, Claude Code 2.1.322, Sonnet 5.5 and Opus 5.5 requested by name). With the hook on, the skill ran in 69 of 72 substantive sessions on each model and on 0 of 72 non-substantive prompts on each model. All six pass criteria set before the run were met on both models. See [docs/ANALYSIS_PLAN_0.4.1.md](docs/ANALYSIS_PLAN_0.4.1.md) and [results/RESULTS.md](results/RESULTS.md).

## 0.4.0 - 2026-11-05

- **Changed default: the activation hook is now on.** Before 0.4.0 it did nothing unless `CAPABILITY_SCOUT_HOOK` was set to `on`. Now it runs unless `CAPABILITY_SCOUT_HOOK` is `off` or `0`. To turn it off, add `"env": {"CAPABILITY_SCOUT_HOOK": "off"}` to your Claude Code `settings.json`, or set the variable before starting Claude Code. See [docs/HOOK.md](docs/HOOK.md).
- The rules for which messages count as substantive work are unchanged.
- `plugin.json` now has `author`, `homepage`, `repository` and `license`.
- New offline tests for the default, opting out, quiet prompts and state storage (`tests/offline/test_default_on.py`).
- Tested live on 2026-11-05 and 2026-11-06 (1,008 sessions, Claude Code 2.1.318). With the hook on, the skill ran in 90 of 90 substantive sessions on each model. It also ran on 11 of 36 non-substantive prompts with the default model and 5 of 36 with Opus, which misses the 10% limit set before the test. See [results/RESULTS.md](results/RESULTS.md).

## 0.3.3 - 2026-10-27

- Pasted material (code, commands, quotes, tables, long documents) no longer triggers the hook.
- Messages that forbid installs no longer trigger the approval reminder.
- Approving or acting on items already proposed counts as a follow-up, not a new task.
- Documented the cache files Claude Code itself writes during a marketplace search.
- Tested offline only.

## 0.3.2 - 2026-10-17

- "Get", "list", "show" and "pull up" requests that name something concrete now start an assessment.
- The skill defines approval as two steps: propose one named item, then act only after the user confirms that item.
- The hook adds an approval reminder when a message asks to install, download, enable or connect something.

## 0.3.1 - 2026-10-17

- An assessment is recorded only when Claude Code reports an explicitly successful capability-scout skill call.
- State locking fails closed, and state files must be readable by the owner only.

## 0.3.0 - 2026-10-17

- An assessment request is no longer treated as a completed assessment; the hook retries at most twice per task.
- Private, owner-only state storage with atomic writes and locking (`lib/scout_store.py`).
- The skill splits a task into parts and picks one specialist per part, and always checks the directory once for review, audit, test or security tasks.

## 0.2.0 - 2026-10-17

- Replaced the 8-word rule with a classifier for short but substantive requests.
- The hook can ask for a new assessment when a different task starts in the same session.
- Removed the experimental "nudge" and "digest" hook modes.
