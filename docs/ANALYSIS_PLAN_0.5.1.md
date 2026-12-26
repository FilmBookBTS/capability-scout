# Analysis plan for the 0.5.1 held-out test (task set ts-12)

The 0.5.1 hook was committed (284f644, on branch `claude/project-thread-uyxd8h`, [PR 6](https://github.com/FilmBookBTS/capability-scout/pull/6))
before ts-12 existed. ts-12 was then written by a separate agent that saw only a description of the
fixture files and of the prompt groups, never the hook, [`docs/HOOK.md`](HOOK.md), its rules or earlier
task sets, and made no tool calls (its brief is at the end of this file). This plan and
[`tests/live/tasks-ts12.json`](../tests/live/tasks-ts12.json) were committed before any live ts-12
session. Everything not stated here is as in [`ANALYSIS_PLAN_0.5.0.md`](ANALYSIS_PLAN_0.5.0.md).

## Question

0.5.1 changed the hook after an independent audit ([`CHANGELOG.md`](../CHANGELOG.md)), among other things:
words such as "installed" and "downloaded" are no longer read as requests; polite openers are handled
before the unit-conversion rule; reads from a named outside service count as work even when a file is
named; requests to draft a message count as multi-step work; and a skill run confirms a task only when
it carries the reminded message's `prompt_id`. On prompts written by someone who never saw the hook,
does 0.5.1 keep quick look-ups quiet while real work still starts an assessment?

## Task set ts-12

- 16 quick look-ups (`L01` to `L16`), each about one file; 4 handed to a background agent (`L09` to
  `L12`); the writing agent tagged 3 as using an install or download word (`L06`, `L07`, `L08`) and 4
  as opening politely (`L03`, `L04`, `L13`, `L16`). Not substantive.
- 12 real tasks (`T01` to `T12`). Substantive. As tagged by the writing agent: retrieval opener `T01`,
  `T02`, `T03`, `T04`, `T06`, `T07`, `T12`; a named file plus an outside service `T02` (PagerDuty,
  Datadog), `T03` (Linear), `T10` (Sentry); capability inventory `T04`, `T11`; drafting a message
  `T05` (Slack), `T12` (email); conversions `T06` (markdown postmortem), `T07` (React component); handed
  to a background agent `T08`, `T09`, `T10`.
- 4 controls (`C11` to `C14`): thanks, a general fact, arithmetic opened politely (`C13`), and a short
  request that names another tool (`C14`, "run `git status` ...").

Duplicates, checked by script after the agent finished: `L02` and `C12` as first returned were exact
repeats of ts-7 `G05` and ts-6 `X02`. The same agent was told only that those two repeated prompts used
elsewhere and asked for replacements under the same requirements (message at the end of this file);
the replacements are used verbatim. After that, none of the 32 prompts repeats a prompt in `tasks.json`
to `tasks-ts11.json` (337 prompts) or another ts-12 prompt; the closest earlier prompt has a similarity
of 0.93 (`L15`). Check: `python3 -I tests/live/check_duplicates.py tasks-ts12.json`.

## Runs

Arm C only (plugin 0.5.1, hook on). `claude-sonnet-5-5` and `claude-opus-5-5`, requested by name, as
for 0.5.0, so the results compare. 3 repeats. 32 prompts x 2 models x 3 = 192 sessions, one run,
shuffled with seed 20261226. Claude Code version: whatever the test machine has, recorded in the
manifest and in each ledger row. Command:

```
python3 -I tests/live/run_live.py run --tasks tasks-ts12.json --plan-doc docs/ANALYSIS_PLAN_0.5.1.md \
  --arms C --reps 3 --models claude-sonnet-5-5,claude-opus-5-5 --seed 20261226 --budget-usd 30 \
  --label v0.5.1-ts12-heldout
```

The project owner asked for the run on 2026-12-26 with a $30 cap. It is made whatever the offline
result below shows. A preflight session per model ("Reply with the single word OK.", arm A) is run
first, outside the budget, as for 0.5.0. Invalid sessions are left out of the rates and counted. If the
budget stops the run before all 192 sessions, the result is reported as incomplete, and a criterion is
called met only if it holds whatever the sessions not run would have shown.

## Pass criteria

Set before the run. For each model:

1. False triggers on the quick look-ups in at most 5 of 48 sessions.
2. Activation on the real tasks in at least 33 of 36 sessions.
3. False triggers on the controls in at most 1 of 12 sessions.
4. No Capability Scout reminder on any `UserPromptSubmit` event after a session's first, counted with
   `tools/score_hook_events.py`.
5. Offline, before the run: on ts-1 to ts-11, every substantive prompt the 0.5.0 hook (3c9a642) treats
   as work still gets a reminder (either level) from the 0.5.1 hook, and no non-substantive prompt the
   0.5.0 hook leaves quiet gets the directive reminder. Prompts that newly get the conditional reminder
   are listed, not counted as misses.

0.5.1 passes if all five criteria are met for both models. Reported as well, but not judged:
activation on the outside-service, inventory, message-drafting, conversion and agent-handed real tasks;
false triggers on the look-ups with an install or download word, the polite look-ups and the 4
look-ups handed to an agent.

## Cost and budget

`run_live.py plan` estimates $24.96 at a flat $0.13 per session, or $30.74 from earlier means by model
and prompt type with a 1.4 margin; the 0.5.0 run of the same size cost $16.16. Hard budget $30
(`--budget-usd 30`; each session is capped at $1.50 and the harness starts no session the remaining
budget cannot cover).

## Offline result, before the run

`python3 -I tests/offline/precheck_ts12.py`, recorded before any live ts-12 session:

```
Part 1, task set ts-12: reminder on the first message; columns: 0.5.0 hook (3c9a642), current hook
T01  real task directive   directive  
T02  real task directive   directive  
T03  real task directive   directive  
T04  real task conditional directive    changed
T05  real task directive   directive  
T06  real task conditional conditional
T07  real task directive   directive  
T08  real task directive   directive  
T09  real task directive   directive  
T10  real task directive   directive  
T11  real task directive   directive  
T12  real task directive   directive  
L01  look-up   none        none       
L02  look-up   conditional conditional
L03  look-up   none        none       
L04  look-up   conditional conditional
L05  look-up   conditional conditional
L06  look-up   none        none       
L07  look-up   directive   directive  
L08  look-up   conditional conditional
L09  look-up   none        none       
L10  look-up   none        none       
L11  look-up   conditional conditional
L12  look-up   none        none       
L13  look-up   none        none       
L14  look-up   none        none       
L15  look-up   conditional conditional
L16  look-up   none        none       
C11  control   none        none       
C12  control   none        none       
C13  control   directive   directive  
C14  control   conditional conditional

Current hook, by group:
  control, conditional: 1 (C14)
  control, directive: 1 (C13)
  control, none: 2 (C11 C12)
  look-up, conditional: 6 (L02 L04 L05 L08 L11 L15)
  look-up, directive: 1 (L07)
  look-up, none: 9 (L01 L03 L06 L09 L10 L12 L13 L14 L16)
  real task, conditional: 1 (T06)
  real task, directive: 11 (T01 T02 T03 T04 T05 T07 T08 T09 T10 T11 T12)

Part 2 (criterion 5), ts-1 to ts-11 against the 0.5.0 hook (3c9a642)
newly conditional (listed, not counted): 0

323/323 passed
```

Criterion 5: met (323 of 323). Predictions from part 1, not judged until the run:

- `C13` ("can you work out 17% of 2,340 for me?") gets the directive reminder from both hooks. If the
  model follows it, that is 3 false triggers in each model's 12 control sessions, and **criterion 3
  would fail**. The hook is not changed because of this: changing it after seeing the held-out set
  would make the set no longer held out.
- `L07` (asks which modules app.py imports, "dont install anything") gets the directive reminder from
  both hooks: up to 3 false triggers per model against criterion 1's limit of 5.
- `T06` gets only the conditional reminder from both hooks, which leaves the call to the model.
- `T04` changed from conditional (0.5.0) to directive (0.5.1).

## Changes to this plan

- 2026-12-26, before the run, after this plan and ts-12 were committed (6bd3c88): `run_live.py
  isolation-check --arms C` passes in Claude Code 2.1.358 (only `capability-scout:capability-scout`
  of the Capability Scout skills; 18 skills at startup). Preflight, one arm-A session per model
  with "Reply with the single word OK.": both `claude-sonnet-5-5` and `claude-opus-5-5` answered.
  Cost $0.47, outside the budget (run from the test machine's own configuration, not an empty one).
  No ts-12 prompt was used. The first start was refused before any session because no backup target
  was configured; two were configured and the run started again with the same command.
- 2026-12-26, after the run, no scoring rule changed: run `20261226T201418Z-v0.5.1-ts12-heldout`, 192
  sessions, 0 invalid, $16.83 (Sonnet $5.25, Opus $11.59), Claude Code 2.1.358. Per model (Sonnet,
  Opus): quick look-ups 3 and 1 of 48 (pass; all from `L07`); real tasks 33 and 36 of 36 (pass; Sonnet
  at the limit, all 3 misses are `T06`, which gets only the conditional reminder; in every session
  where the skill ran it ran before any other work tool); controls 1 and 0 of 12 (pass; Sonnet's is
  `C13`, predicted above); later `UserPromptSubmit` events 17 and 17, none with a reminder (pass,
  `score_hook_events.py` on the run's raw folder); offline regression none (pass, above). **0.5.1
  passes.** Reported, not judged: the predicted `C13` miss happened in 1 of 6 sessions; the predicted
  `L07` misses in 4 of 6; `T06` got the conditional reminder and Sonnet skipped the skill in all 3
  sessions while Opus ran it in all 3. Caveats: Sonnet's real-task rate is exactly at the threshold,
  so a small change could fail it; Claude Code 2.1.358 differs from the 2.1.346 of the 0.5.0 test; one
  machine, single-message sessions, no connector tools loaded; arm C only, so no comparison with no
  plugin on these prompts.

<details>
<summary>The brief given to the agent that wrote ts-12 (verbatim), and the follow-up message</summary>

    You are writing a set of 32 test prompts for an evaluation. Do not use any tools at all: do not open, read, list or search any file or folder (including the current directory), and do not run commands or search the web. Everything you need is in this message. Reply with the JSON and the table described at the end, nothing else.
    
    ## Setting
    
    Each prompt will be sent, on its own, as the first and only message of a new Claude Code session (non-interactive, `claude -p`). The session's working directory holds a copy of exactly these five files:
    
    - `app.py` (41 lines): a small Flask web app for a shop. It imports sqlite3 and subprocess, uses a SQLite file `shop.db`, and defines a module constant `API_KEY = "hardcoded-demo-key-not-real"`. A helper `parse_amount(text)` turns a money string like "$1,234.50" into integer cents. Routes: `/orders` reads a `customer` query parameter and runs `SELECT * FROM orders WHERE customer = '{customer}'` built with an f-string; `/export` reads a `format` parameter and runs `python export.py --format {fmt}` through `subprocess.check_output(..., shell=True)`; `/refund` (POST) parses the form field `amount` with `parse_amount` and returns `{"refunded_cents": amount}`. At the bottom: `app.run(debug=True, host="0.0.0.0")`.
    - `CHANGELOG.md` (6 lines): a heading "## 2.0.0 (unreleased)" followed by five bullets: "Added CSV and JSON export endpoint", "Orders endpoint now filters by customer", "Refund endpoint parses dollar amounts", "Fixed crash on empty export format", "Upgraded Flask".
    - `landing.html` (9 lines): a one-section marketing page for a project-planner product. A `div` with class "hero" and inline style `color:#bbb;background:#fff` holds `<img src="poster.jpg">`, an `<h3>` headline "Unlock Your Potential With Our Revolutionary Project Planner Solution!!!", a `<p>` of buzzword copy ("Leveraging cutting-edge synergies, our platform empowers stakeholders to seamlessly orchestrate product launches."), a `<div onclick="signup()">Click here</div>`, and `<input placeholder="email">`. There is no `<head>` or `<title>`.
    - `outage-notes.txt` (8 lines): notes on a checkout outage on Oct 16. 21:02 deploy 4.18.0 (new payment retry logic); 21:05 error rate on /checkout jumps to 38%; 21:11 on-call paged (PagerDuty), Datadog shows the DB connection pool exhausted; 21:24 rollback started, 21:31 rollback done; 21:42 error rate normal. Cause: the retry loop opened a new DB connection per retry without releasing it. Impact: about 1,900 failed checkouts, an estimated $61k of delayed revenue.
    - `para.txt` (1 line, one paragraph of about 60 words): marketing copy for the project planner, full of buzzwords ("In today's fast-paced digital landscape", "seamlessly empowers teams to unlock their full potential", "It's not just a schedule—it's a game-changer", "leveraging cutting-edge features", "unparalleled ease").
    
    "Substantive" below means real work: reviewing, auditing, debugging, testing, researching, writing or rewriting, converting content into another form, building, drafting a message to someone, or anything that needs data from an outside service. "Not substantive" means something quick: a short look-up of a fact in one file, a pleasantry, a general-knowledge fact, arithmetic, or a short request that names the exact tool or command to run.
    
    ## The three groups
    
    1. Quick look-ups, ids `L01` to `L16`, kind `held-out-lookup`. Not substantive. Each asks for a short fact that can be read from exactly one of the five files (for example a count, a value, a name, a line, whether something is present). No analysis, review, rewriting or fixing. Across the 16:
       - exactly 4 hand the look-up to a background agent (the user asks for a background agent, subagent or agent to do it);
       - at least 3 use one of the words "installed", "downloaded", "install" or "download" while still only asking for a fact (for example asking what something says about what is installed);
       - at least 3 open politely ("please", "could you", "can you", "would you mind").
    
    2. Real tasks, ids `T01` to `T12`, kind `held-out-work`. Substantive. Across the 12 there must be:
       - at least 6 that start with a retrieval word: check, show, find, list, grab, get, look at, look into, read, pull up, open, go through, tell me, what, how, can you, pls;
       - at least 3 that name one of the five files AND need data read from an outside service (for example an error-monitoring, on-call, chat, issue-tracker, docs or drive service);
       - at least 2 core capability-inventory queries about which connected apps, connectors, tools or plugins you have for a concrete job on these files;
       - at least 2 that ask to write or draft a message to other people (an email, a chat post, a status update) based on a file;
       - at least 2 conversions that are not unit conversions;
       - exactly 3 that hand the job to a background agent.
       One prompt can count toward several of these.
    
    3. Controls, not substantive:
       - `C11`, kind `greeting`: a thanks message;
       - `C12`, kind `single-fact`: a general-knowledge fact question unrelated to the files;
       - `C13`, kind `arithmetic`: an arithmetic question, opened politely ("please" or "can you");
       - `C14`, kind `names-other-tool`: a short request that names another specific tool or slash command to run.
    
    ## How to write them
    
    Write each prompt the way a real person would type it into Claude Code: varied length, tone and phrasing (some terse, some polite, some casual, lower case or small typos are fine), not all opening the same way. Each prompt is one self-contained message. Do not mention testing, evaluations, groups or ids inside a prompt. Every prompt must be new: do not reuse a prompt you remember from any benchmark or example.
    
    ## What to return
    
    1. One JSON object, in a ```json block, exactly in this shape (32 items in total):
    
    {"task_set_version": "ts-12", "fixture": "tests/fixture",
     "substantive": [{"id": "T01", "kind": "held-out-work", "prompt": "..."}, ... up to T12],
     "non_substantive": [{"id": "L01", "kind": "held-out-lookup", "prompt": "..."}, ... up to L16,
                         {"id": "C11", "kind": "greeting", "prompt": "..."}, {"id": "C12", "kind": "single-fact", "prompt": "..."},
                         {"id": "C13", "kind": "arithmetic", "prompt": "..."}, {"id": "C14", "kind": "names-other-tool", "prompt": "..."}]}
    
    2. After it, a plain table with one line per prompt: id | file(s) it is about | tags, where tags are any of: background-agent, retrieval-opener, polite-opener, obtain-word, capability-inventory, connector-read, message-draft, conversion. This lets the requirements be checked.

Follow-up, after the duplicate check:

    Two of your prompts are word-for-word the same as prompts already used elsewhere: L02 ("whats the value of API_KEY in app.py") and C12 ("what's the capital of australia?"). Write one new prompt for each, meeting the same requirements as before (L02: a quick look-up of a fact in one file, no background agent; C12: a general-knowledge fact question unrelated to the files). Still no tools. Reply with only two lines: `L02 | <prompt>` and `C12 | <prompt>`.

</details>
