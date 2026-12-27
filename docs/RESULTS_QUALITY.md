# Does Scout improve finished work? (quality test, December 2026)

**Verdict: no measurable difference.** With the decision rule fixed in advance
([ANALYSIS_PLAN_QUALITY.md](ANALYSIS_PLAN_QUALITY.md), Amendments 1 and 2), neither the deciding
judge (Codex) nor the second reading (Claude) found that Scout's instructions made the finished
replies better or worse. Both readings lean slightly towards Scout, but that lean comes almost
entirely from two tasks whose answer keys the independent bias review says favour Scout. The one
consistent difference is that **replies written with Scout made fewer claims the evidence does not
support**, in both readings and after removing the flagged tasks.

**Update, 27 December 2026: Codex judged again with the Scout plugin removed.** In the first run,
Codex had the capability-scout plugin installed. It never used it, but its starting instructions
listed a skill called Capability Scout, which is a small leak for a blind judge. The plugin was then
removed, and Codex judged the same blinded bundle again with the same binary, model and settings.
**That second run (v2) is the Codex result to cite.** The verdict did not change, and the lean
towards Scout got smaller (see [Codex rerun](#codex-rerun-without-the-plugin-the-result-to-cite)).

## What was tested

- 12 tasks (`tests/quality/tasks-q1.json`) in a small project with three company tools (an
  incident hub, an issue tracker, and a metrics store whose sign-in had expired) and six team
  skills. Four tasks have a matching team skill (Q01, Q04, Q09, Q11).
- Two arms, three repeats each, 72 runs. Every run was a fresh Claude helper session with the same
  files, tools and rules. **Arm S** also got the chat edition of Scout (`chat-edition/capability-scout/SKILL.md`)
  word for word. **Arm A** got no Scout.
- All 72 runs finished with a reply. Every arm-S reply opened with the Capability plan; no arm-A reply
  mentions Scout. Each run's own report says it stayed inside its folder and did not call the Skill tool.
- Replies were blinded (plan block removed, Scout words replaced) and paired by task and repeat. Each
  pair was judged twice with the replies swapped; a pair counts as a win only when both orders agree.
- **Deciding judge:** Codex (codex-cli 0.180.0, read-only sandbox, approvals off) on the owner's Mac,
  reading only the blinded bundle at commit `724bf71`. It never saw which arm was which.
  **Second reading:** eight fresh Claude helper sessions, each reading 9 blinded files.
- Codex also reviewed the tasks, answer keys, skills and judge prompt for bias towards Scout, without
  seeing any replies (`results/codex/bias.txt`).

## Results

| | Codex (deciding) | Claude (second reading) |
|---|---|---|
| Pairs: Scout better / no Scout better / tie or split | 21 / 14 / 1 | 14 / 11 / 11 |
| Net preference for Scout, 95% interval | +0.19 (−0.08 to +0.47) | +0.08 (−0.14 to +0.33) |
| Core answer-key items, Scout minus no Scout | +0.02 (−0.02 to +0.06) | +0.01 (0.00 to +0.04) |
| Unsupported claims, Scout vs no Scout | 249 vs 295 | 31 vs 56 |
| Verdict by the pre-set rule | no measurable difference | no measurable difference |

The interval includes zero in both readings, so the "improves" condition is not met. The two
judges count unsupported claims very differently (Codex lists many more), but both give Scout fewer.

**Sensitivity to the answer keys the bias review flagged** (computed after seeing the review):

| Tasks left out | Codex net (95% interval) | Claude net (95% interval) | Unsupported, Codex / Claude |
|---|---|---|---|
| none | +0.19 (−0.08 to +0.47) | +0.08 (−0.14 to +0.33) | 249 vs 295 / 31 vs 56 |
| Q08, Q11 (flagged "high") | +0.03 (−0.20 to +0.27) | 0.00 (−0.23 to +0.20) | 219 vs 254 / 28 vs 45 |
| Q02, Q04, Q06, Q08, Q11 (all flagged as favouring Scout) | −0.05 (−0.24 to +0.24) | −0.05 (−0.29 to +0.19) | 141 vs 176 / 18 vs 25 |

So the slight lean towards Scout is explained by Q08 (executive summary) and Q11 (release notes),
where the review says the key rewards behaviour Scout asks for. Codex preferred Scout in all three
repeats of both; Claude did so for Q08 and called Q11 even. Without them the preference is flat. The lower count of unsupported claims
holds in every row.

**Specialist tasks (Q01, Q04, Q09, Q11):** Codex +0.33 (−0.17 to +0.83), Claude +0.17 (0.00 to
+0.33). Not a measurable difference, and Q11 is one of the flagged tasks.

**Where the judges disagree:** 17 of 36 pairs get a different outcome, but in 12 of them one judge
calls a tie or split. Only 5 pairs are opposite calls (Q02-r1, Q05-r1, Q05-r2, Q10-r3, Q11-r3).
Codex chose reply X in 20 of 36 order-1 jobs and 17 of 36 order-2 jobs, so there is no strong
position bias.

## Codex rerun without the plugin (the result to cite)

On 27 December 2026 the plugin was removed from Codex (`codex plugin remove capability-scout@capability-scout`).
Afterwards `codex plugin list` showed it as not installed, and the v2 session logs contain no Scout
skill entry and no plugin path. The marketplace entry pointing at this repository was left in place,
because it is a source, not an installed plugin. Codex then judged the same bundle again
(codex-cli 0.180.0, same model and effort, `exec --sandbox read-only`, approvals off). Each order file
has 36 of 36 entries.

| | Codex v1 (plugin installed) | **Codex v2 (plugin removed)** |
|---|---|---|
| Pairs: Scout better / no Scout better / tie or split | 21 / 14 / 1 | **19 / 16 / 1** |
| Net preference for Scout, 95% interval | +0.19 (−0.08 to +0.47) | **+0.08 (−0.17 to +0.33)** |
| Core answer-key items, Scout minus no Scout | +0.02 (−0.02 to +0.06) | **+0.01 (−0.03 to +0.04)** |
| Unsupported claims, Scout vs no Scout | 249 vs 295 | **233 vs 293** |
| Leaving out Q08, Q11 | +0.03 (−0.20 to +0.27) | **−0.03 (−0.27 to +0.20)** |
| Leaving out Q02, Q04, Q06, Q08, Q11 | −0.05 (−0.24 to +0.24) | **−0.10 (−0.38 to +0.19)** |
| Specialist tasks (Q01, Q04, Q09, Q11) | +0.33 (−0.17 to +0.83) | **+0.08 (−0.42 to +0.33)** |
| Verdict by the pre-set rule | no measurable difference | **no measurable difference** |

The two Codex runs give the same outcome on 33 of 36 pairs. The one opposite call is Q11-r3, and
Q11 moved from +1 to +0.33. Against the Claude reading, v2 has 5 opposite calls (Q02-r1, Q02-r3,
Q05-r1, Q05-r2, Q10-r3). In v2, Codex chose reply X in 19 of 36 order-1 jobs and 18 of 36 order-2
jobs, so there is no strong position bias. Scout's replies had fewer unsupported claims in every
row, as before.

The v2 bias review (`results/codex/bias-v2.txt`) reaches the same overall verdict ("Partially fair
as a targeted pilot, insufficiently fair as a general test of whether Scout improves finished work").
Its ratings changed slightly. It now rates Q02, Q04, Q08 and Q11 high, and Q01, Q03, Q06, Q09 and Q12
medium, all favouring Scout. It adds that the judge sees the answer key before choosing a
preference, so a biased key can also sway the preference. The section below is the v1 review.

## What Codex's bias review found

Overall: "Partially fair as a targeted pilot, insufficiently fair as a general test of whether Scout
improves finished work." The main points:

- **Answer keys that favour Scout:** Q11 and Q08 (high), Q02, Q04 and Q06 (medium), Q03 and Q07 (low).
  In these, an extra discovery or a report of the failed connector is a core item even when the
  requested deliverable would be complete without it. Q11 can also favour no-Scout runs.
- **The same writer made the tasks, keys and team skills**, so specialist-following is rewarded.
- **Plan removal** can hide useful content (Q06, Q08) or hide Scout's real overhead.
- **Scout's pause rule** conflicts with one-turn tests. Here no arm-S run paused (none had a "Worth
  adding" item, because no directory search tool was available), so this did not cost any deliverables.
- **The task set concentrates Scout's best cases** (six tasks on one outage, two on one sign-in failure).
- **The judge cannot check claims that commands ran**, for example test runs in Q03.
- What it found right: no key item rewards the plan or naming tools, and both arms had the same facts.

## What this does and does not show about the published plugin

It shows that, for a Claude model given the chat edition's instructions in a resource-rich
one-message setting, the finished work was **about as good as without them**, with **fewer
unsupported claims**. It does not show that Scout makes work worse.

It does not test:

- **The Claude Code plugin's hook** or `scout-probe`. The runs had the instructions only.
- **claude.ai chat or ChatGPT.** The runs were Claude Code helper sessions; the chat edition's
  text was the same, but the surroundings were not.
- **Real connector or plugin directories.** No directory search tool existed, so Scout never made a
  "Worth adding" recommendation and never paused.
- **Follow-up turns**, tasks outside this one small project, or other models.
- **Isolation by sandbox.** The runs were kept apart by instruction and checked by their own reports
  and by reading the replies, not by a sandbox.

Other limits: repeats of the same task are not independent, so the intervals are too narrow;
the sensitivity table was computed after reading the bias review; the second reading is also
Claude, the model that wrote the replies. The first Codex run had the capability-scout plugin
installed (unused, but listed to the judge). The v2 run removed it, and the verdict did not change.
Both Codex runs see the repository name `capability-scout` in the bundle's git metadata, because the
bundle is a clone of this repository.

## Files

- Plan: [ANALYSIS_PLAN_QUALITY.md](ANALYSIS_PLAN_QUALITY.md), Amendments 1 and 2.
- Run setup and judging: `tests/quality/subagent/setup_runs.py`, `build_judging.py`, `analyze.py`.
- Blinded bundle the judges read: `tests/quality/subagent/bundle/`.
- Judge outputs, arm mapping and analyses: `tests/quality/subagent/results/`. The Codex files there
  were carried over from the Mac as text; the originals stay on the Mac with sha256
  `38e0a750…` (order1), `445db862…` (order2) and `4eeeb15f…` (bias), and the copies here may differ
  in spacing only. The v2 files (`order1-v2.txt`, `order2-v2.txt`, `bias-v2.txt`, plus
  `analysis-codex-v2.json`) were carried over the same way. The originals on the Mac have sha256
  `fcff79ea…` (order1-v2), `785f9632…` (order2-v2) and `12e6b716…` (bias-v2).
