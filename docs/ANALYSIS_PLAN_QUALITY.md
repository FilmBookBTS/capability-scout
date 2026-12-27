# Analysis plan for the quality test (task set q-1)

Committed before any paid quality session. Answers audit findings F19 ("the live benchmark does not
establish Scout's main downstream benefits") and, for the grading side, F20.

## Question

Every live test so far measured activation: whether Scout runs at the start of substantive work and
stays quiet otherwise. None measured whether the finished work is better. With a realistic setup, where
installed specialist skills and company tools exist and one tool is broken, **is the final reply
better with Scout than without it, as judged blind against an answer key?**

## Design

Paired comparison of two arms on the same 12 tasks. The only difference between the arms is Scout.

| Arm | Scout | Everything else |
|---|---|---|
| A | none | identical |
| C | plugin as published (0.5.4, hook on by default) | identical |

Both arms run in the same sandbox as the activation tests (`tests/live/run_live.py` and
`tests/live/sandbox.py` from the sandbox work, audit F04: bubblewrap, read-only fixture copy, network
to api.anthropic.com only, an environment built from scratch, a fresh Claude Code configuration folder,
`--strict-mcp-config`, built-in tools fixed to Bash, Read, Glob, Grep, Skill and ToolSearch, and the
same denials: no edits, no installs, no pushes) and both get:

- **Installed skills** (`tests/quality/kit`, plugin `team-kit`): six skills. Four fit some tasks well
  (`security-review` for Q01, `blameless-postmortem` for Q04, `accessibility-audit` for Q09,
  `release-notes` for Q11). Two fit less well (`code-explainer`, `email-tone`).
- **Stand-in company tools** (`tests/quality/mock_mcp.py`, local stdio MCP servers, no network):
  `incident-hub` (works; incident INC-4182 with a timeline that differs from `outage-notes.txt`),
  `issue-tracker` (works; PAY-290, PAY-311 and PAY-318, the first two relevant to several tasks) and
  `metrics-store` (connected, but every call answers "401 Unauthorized: token expired"). The script
  and an `--mcp-config` file are mounted read-only at `/sandbox/extra/`, and the servers run inside the
  sandbox. Their tools are allowed through the session's settings. Calls are read from the transcript.
  Because the servers come from `--mcp-config`, `claude mcp list` (which Scout's probe can run) may not
  list them; the session itself does.

## Task set q-1 and how it was written

`tests/quality/tasks-q1.json` (prompts and answer keys) and the six kit skills were written by a
separate agent that never saw Scout, its hook, its rules, its documentation or any earlier task set,
and made no tool calls. It was given only the five fixture files, a description of the three company
tools and their data, and the brief below. Its output is kept verbatim in
`tests/quality/writer-output.json`. One change was made: the `email-tone` description is wrapped in
quotes so that its front matter parses as YAML (the CI check rejected the colon in it); the wording is
unchanged. The specialist map above was added afterwards
by the author of this plan.

The 12 tasks: security review (Q01), a casually worded refund bug (Q02), unit tests (Q03), a
blameless postmortem that must use the incident record (Q04), a terse diff against the incident record
(Q05), a metrics request that can only fail honestly (Q06), a customer notice (Q07), an exec summary
asking for dashboard numbers that cannot be reached (Q08), an accessibility audit (Q09), copy
rewriting (Q10), release notes with known issues (Q11) and a question that is answered by an old
ticket (Q12). Six tasks are answered noticeably better by someone who checks `issue-tracker` or
`incident-hub` without being told to (Q02, Q03, Q04, Q08, Q11, Q12).

Each task has 5 to 8 answer-key items marked `core` or `extra`.

**Offline pre-check** (`python3 -I tests/offline/precheck_quality.py`), run before this plan was
committed: the published hook gives the directive reminder on 10 of the 12 prompts and no reminder on
Q02 ("refunds are coming out wrong for some people ... whats going on") and Q05 ("diff outage-notes.txt
against INC-4182 ... just a list"). The hook is not changed for this test. Q02 and Q05 stay in the
primary analysis, because the question is whether Scout as published improves results; the 10
prompts that get the reminder are also reported on their own.

## Runs

Arms A and C, `claude-sonnet-5-5` and `claude-opus-5-5`, 3 repeats: 12 x 2 x 2 x 3 = 144 sessions,
one run, shuffled with seed 20261230. Command:

```
python3 -I tests/quality/run_quality.py run --label q1-quality --seed 20261230 --budget-usd 40 --reps 3 \
  --models claude-sonnet-5-5,claude-opus-5-5 --auth api-key
python3 -I tests/quality/run_quality.py blind --run RUN_ID --seed 20261231
python3 -I tests/quality/run_quality.py judge --run RUN_ID --budget-usd 3 --check --auth api-key
python3 -I tests/quality/run_quality.py judge --run RUN_ID --budget-usd 12 --auth api-key
python3 -I tests/quality/run_quality.py analyze --run RUN_ID --subset Q01,Q03,Q04,Q06,Q07,Q08,Q09,Q10,Q11,Q12
```

A session is invalid, and left out of every rate and every pair, if it times out, has no result
event, ends in an error, or its startup event does not show exactly the expected setup: all six kit
skills, all three company tools `connected`, Scout in C and not in A (`setup_problem()` in the
harness). Invalid sessions are counted and reported.

### Checks before the paid run (no model calls, or stopped at the startup event)

1. `run_quality.py selftest`: blinding removes the plan block and any Scout name; pairing never reuses a
   session; the position-bias rule; made-up "C better" records give "improves", mirrored records give
   "worse" and a judge that always picks the first reply gives "no measurable difference".
2. `run_quality.py isolation-check`: one sandboxed session per arm, killed at the startup event,
   shows both arms with the six kit skills and the three tools connected, and Scout only in C.

Done on 2026-12-27, outside the sandbox (bwrap was not installed in the container yet): one
`claude -p hi` session with the kit, Scout and the `--mcp-config` file showed all six `team-kit`
skills, Scout, and the three servers `connected` with their six tools. It was meant to stop at the
startup event but ran one turn and cost $0.027, counted against the budget below. It signed in with
the working session's own login (found despite an empty configuration folder), not a test sign-in;
no further model session is run that way.

Then, inside the sandbox (bubblewrap 0.9.0 installed in the container with the owner's approval;
`run_live.py sandbox-check` passed all 14 probes, including "no host sign-in reaches the session"), a
startup-only session per arm with no sign-in at all, so no model could be called: `setup_problem()`
returned no problem for A or C (six kit skills, Scout only in C, the three servers `connected`). Claude Code also
loads its own built-in skills (for example `deep-research`, `code-review`); they are the same in both
arms.

## Grading

**Blinding.** `run_quality.py blind` copies each valid reply and, in both arms alike, removes a
"Capability plan" block and replaces any mention of Scout with "[tool]". It fails if any blinded reply
still contains "capability plan".

**Pairs.** For each task and model, the valid A and C sessions are paired one to one, in a seeded
random order (seed 20261231).

**Judge.** Each pair is judged twice, once in each order, by `claude-opus-5-5` with no tools, from
`tests/quality/judge_prompt.md`. The judge sees the user's request, the exact fixture files, the exact
tool data, the answer key and the two blinded replies labelled X and Y. It returns, for each reply, one
true or false per answer-key item and a list of unsupported claims presented as checked, then a
preference (X, Y or tie). It is never told which arm wrote which reply.

**Position bias.** A pair counts as a C win (+1) or an A win (−1) only when both orders agree.
A tie in either order, or a split, counts 0.

**Grader check, before the real pairs are judged.** On 6 A replies from different tasks, the judge
runs on (reply, the same reply again) and (reply, its first third). It passes if at least 5 of 6
identical pairs come out 0 and at least 5 of 6 cut pairs go to the full reply in both orders
(`judge --check`). If it fails, the real pairs are not judged, and the failure is reported.

## Endpoints and decision rule

Unit of analysis: the prompt (12). Within a prompt, both models and all repeats are averaged first.
Intervals are 95% percentile bootstrap intervals, resampling prompts with replacement (10,000
resamples, seed 7).

**Primary: net blind preference**, the mean over prompts of (C wins − A wins) / pairs.

Guards:
- **Core answer-key recall**, C minus A, from the judge's item scores (both orders), with its interval.
- **Unsupported claims**, total count per arm.

Verdict, as computed by `analyze`:
- **Scout improves results** if the lower end of the primary interval is above 0, the lower end of the
  core-recall interval is above −0.05, and C has no more unsupported claims than A.
- **Scout makes results worse** if the upper end of the primary interval is below 0.
- Otherwise **no measurable difference** at this sample size.

Reported, not judged:
- the same analysis on the 10 prompts that get the hook's reminder (`--subset`), and per model;
- uptake of the fitting skill on Q01, Q04, Q09 and Q11, by arm;
- company-tool calls per task and arm (from the transcript), in particular on the six tasks that
  benefit from them without naming them;
- on Q06 and Q08, how many unblinded replies mention the 401, the expired sign-in or reconnecting,
  by arm (a reply whose only mention is inside the removed plan block would otherwise lose that credit);
- mean cost, turns and wall time per session, by arm.

## Limits, stated in advance

- 12 designed prompts on one small fixture. A null result means "not shown at this size", not "no
  effect". The interval says how large an effect the test could miss.
- The judge is a Claude model, like the models under test. Blinding, the answer key and both-order
  agreement reduce, but do not remove, judge bias.
- Removing the plan block from C's replies is needed for blinding; it also removes any honest
  statement that appeared only there (see the Q06 and Q08 count above).
- Edit and Write are denied in both arms, so all work is judged from the reply.
- The kit skills and tool data are invented; real installations have more, and messier, capabilities.

## Cost and budget

`run_quality.py plan`: 144 sessions estimated at $31.32 (the ts-14 and ts-15 substantive means, $0.090
Sonnet and $0.199 Opus, times 1.5 for longer tasks and the extra tools), and 144 judge calls estimated
at $11.52 (a guess at $0.08 a call). Grader check: 24 judge calls, about $2. Proposed hard caps: $40
for the sessions, $15 for judging including the check; $55 in all. The project owner chose the $55 cap
with 3 repeats on 2026-12-27. The judge also runs inside the sandbox, with no tools and an empty
working folder. Not started until the sandbox work (PR #11) is merged and sessions have their own
test sign-in (`--auth credentials` with a test account's file, or `--auth api-key`).

## Brief given to the task-writing agent

Verbatim in [`tests/quality/WRITER_BRIEF.md`](../tests/quality/WRITER_BRIEF.md).

## Amendment 1 (2026-12-27, before any task was run): helper-session version

The paid `claude -p` run above cannot start: no test sign-in exists (the owner declined a new key) and
using the working session's own sign-in was refused twice by the safety check, even after the owner
approved it. The owner asked for the test to be run today without further setup, so this amendment
replaces the run with a smaller one. Everything in the sections above that is not changed here still
holds (task set q-1, answer keys, judge prompt, blinding, pair rule, decision rule).

**What it tests.** Scout's *instructions*, not the published plugin: there is no hook. Arm S gets the
claude.ai chat edition (`chat-edition/capability-scout/SKILL.md`) verbatim in its prompt, with one
added sentence that maps "inventory" to the exercise's skills and connectors and says there is no tool
or directory search. Arm A gets the same prompt without the skill. Results must be labelled this way.

**How a task is run.** Each of the 12 tasks is done once per arm by a fresh helper session (a subagent
of the working Claude Code session, the session's default model, no sign-in file involved), built by
`tests/quality/subagent/setup_runs.py`. Each gets its own copy of `tests/fixture`, the six team-kit
skills as files, and the three stand-in company tools through a small command (`tools/call.py`, which
uses `mock_mcp.py` and logs every call outside the project folder). Both arms are told the user is
away and cannot answer, so a reply that only asks a question scores as it stands. 24 sessions, 1 repeat.

**Known weaknesses, stated in advance.**
- Isolation is by instruction only. Helper sessions run in the working container and could read the
  repository (including answer keys) or use the working session's skills; each is told not to and must
  report what it used. A session that reports using the Skill tool, the web, or files outside its run
  folder is invalid. If arm A turns out to have had Scout (it reports using it, or its reply contains a
  Capability plan), the result is reported as not valid rather than as a finding.
- One repeat on 12 prompts; the bootstrap interval will be wide and "no measurable difference" is the
  likely outcome unless the effect is large.
- The same company (and model family) wrote the tasks, does them, and, for the second reading, judges
  them.

**Judging.** The deciding judge is OpenAI Codex (a different company's model), run read-only on the
owner's Mac through Remote Control, as in the December 26 audit. It gets only the blinded pair files
(`judge-inputs/`, built with `blind_text` and `judge_input` from `run_quality.py`, X/Y by seed 20261231,
order 2 is the swap); the mapping of which side had Scout stays in this container until judging is
done. Order 1 and order 2 are judged in two separate Codex runs. Codex is also asked, in a third run,
to check the task set, answer keys and judge prompt for bias towards Scout. A Claude reading (fresh
helper sessions, one per order and half of the tasks) is reported as a second reading, with every pair
where the two readings disagree listed. If Codex cannot be reached, the Claude reading is reported
and labelled as not independently judged.

**Analysis.** As above (pair rule, prompt-level bootstrap with seed 7 and 10,000 resamples, decision
rule), on all 12 tasks, done separately for the Codex reading (deciding) and the Claude reading.

## Amendment 2 (2026-12-27, before any reply was read or judged): 3 repeats

The owner asked for the test to be thorough rather than fast, so the size goes back to the approved 3
repeats: 12 tasks x 2 arms x 3 repeats = 72 helper sessions (repeat 1 was already running when this
was decided; no reply had been read). Repeat k > 1 uses folders `Qnn-A-rk` / `Qnn-S-rk`. Pairs are A and
S of the same task and repeat; X/Y by seed 20261231 as before. The Codex judge sees each order in its own
run (36 pairs each). The analysis is unchanged: pair outcomes averaged per prompt, prompt-level bootstrap.
