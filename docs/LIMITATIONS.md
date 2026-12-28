# Limitations

Plain statements of what the tests do and do not show, and what Capability Scout does not do.

## What the tests show

- **One setting.** All live sessions ran in one Linux cloud container, with Claude Code 2.1.318
  (0.4.0, task set `ts-1`), 2.1.322 (0.4.1 and 0.4.2, task sets `ts-2` and `ts-3`) or 2.1.323
  (0.4.3 to 0.4.6, task sets `ts-4` to `ts-10`), in November 2026, and 2.1.346 (0.5.0, task set
  `ts-11`) in December 2026. Each session had its own configuration folder with no skills,
  plugins or settings from the machine, but with the account's sign-in copied in. Sessions could
  run `Bash`, and some created files in their fixture copy; the test set-up is not a sandbox (see
  [TEST_METHOD.md](TEST_METHOD.md#live-activation-test)). No connector's tools were
  loaded, and the only skills were those built into Claude Code plus four plugins that loaded in
  every setup on that machine. Claude Code's `ListConnectors` tool could still list the
  connectors of the signed-in account, and some replies mention that list. Most people's setups
  have more skills and working connectors. Results may differ there.
- **Two models.** Sonnet (`claude-sonnet-5-5`) and Opus (`claude-opus-5-5`). For 0.4.0, Sonnet
  was the installation's default model; from 0.4.1 on both were requested by name, because Claude
  Code 2.1.322's default model served Opus. Other models, and later versions of these, were not tested.
- **Task sets.** Task set `ts-1` has 30 substantive tasks and 12 non-substantive prompts; `ts-2`
  has 24 and 24, and was written by the same person who wrote the 0.4.1 fix, before the fix. `ts-3`
  to `ts-5` were also written with their fixes. `ts-6` to `ts-10` were written by separate agents
  that saw only a description of the fixture files, never the hook; `ts-7` and `ts-8` were checked
  offline, not run live, and then used for development. All use the same five small files. They are all in English, all single messages. Each ran 3 times per arm and
  model. Repeated runs of the same task are not independent, so the 95% intervals are narrower
  than they should be.
- **Activation, not quality.** The live test measures whether the skill ran, and whether it ran
  before other work. It does not grade whether the capability plan was right or whether the task
  was done well.
  A separate blind test of finished work found no measurable difference in quality, with fewer
  unsupported claims in replies written with Scout; see [RESULTS_QUALITY.md](RESULTS_QUALITY.md).
- **No web tools in the live test.** Research tasks were tested for activation only.
- **One conversation turn.** The live test does not cover follow-up messages or a new task later
  in the same conversation. An earlier multi-turn check was small; see the ledger row
  `legacy-v0.3.1-continuity:001`.

## The hook

- **It decides with word rules, not a model, and it misfires.** In the live test, the published
  default (hook on) ran the skill on 11 of 36 non-substantive sessions with the default model and
  5 of 36 with Opus. With the default model that was "Convert 5 miles to kilometers." every time,
  and requests that name another skill or tool ("Use the code-review skill to review app.py.")
  most of the time; with Opus it was only requests that name another skill or tool. Both missed
  the plan's limit of 10%. See
  [`results/RESULTS.md`](../results/RESULTS.md#false-triggers-on-non-substantive-prompts). The
  word rules were not changed for 0.4.0. Version 0.4.1 changed them and was tested on new prompts
  (`ts-2`): 0 of 72 non-substantive sessions on each model. Word rules can still be wrong both
  ways.
- **Near-miss tasks passed at exactly the limit.** In the 0.4.1 test, 21 of 24 near-miss sessions
  ran the skill on each model, the minimum the plan allowed. All misses were "Search the web for
  ...": the 0.4.1 hook did not treat a request that starts with "Search" as work. Version 0.4.2
  does; it was retested on 8 new web-research tasks (24 of 24 on each model), not on all of `ts-2`.
- **Background-agent messages.** In Claude Code 2.1.322, a message from a background agent also
  passes through the hook as if it were a new prompt. The 0.4.1 hook asked for an assessment on
  one in its test. Version 0.4.2 ignores them (0 of 24 in its retest). It relies on Claude Code
  wrapping them in `<task-notification>` or `<system-reminder>` blocks; a later Claude Code that
  changes this could bring the problem back.
- **Requests to start a background agent.** Up to 0.4.2 the hook treated a short request such as
  "Launch a background agent to count the words in para.txt" as work (the skill ran in 6 of 9 such
  sessions on each model). Since 0.4.3 the job is judged by itself.
- **Quick look-ups and the conditional reminder.** Word rules alone kept misclassifying some quick
  look-ups on fresh prompts (0.4.4: 9 of 36 and 7 of 36 sessions on the held-out `ts-6`). Since
  0.4.5, questions and requests that only retrieve something get a conditional reminder, and Claude
  decides. In the 0.4.6 held-out test (`ts-10`): look-ups 0 of 48 on each model, real tasks 35 and
  36 of 36, controls 0 of 12. The one missed real task (`T12`, `"get a background agent to look
  into para.txt and CHANGELOG.md and produce a short launch announcement..."`) was an imperative,
  not a question; it got the conditional reminder because `"produce"` was missing from the verb
  lists (fixed in 0.4.7). Also, 4 of the 16 `ts-10` look-ups (`L01`, `L02`, `L04`, `L11`) and 1
  control (`C11`) recurred verbatim from earlier development sets (`ts-7`–`ts-9`); excluding them
  still leaves 0 of 36 look-ups and 0 of 9 controls per model. The controls also included `"run
  /security-review on this"`, the kind of prompt 0.4.6 was changed for, so the controls result is
  weaker evidence.
- **Without the hook, the skill often does not run.** With the hook off, the skill ran in 35 of
  90 substantive sessions on each model.
- The hook runs only in Claude Code. claude.ai chat ignores plugin hooks.

## The chat edition

- **Not formally tested in claude.ai chat.** Its text was tested inside Claude Code (arm T),
  which is a different product. The protocol for a chat test is in
  [CHAT_PROTOCOL.md](CHAT_PROTOCOL.md). Until results from it are in the ledger, how the chat
  edition behaves in chat is not measured. A 6-chat check by hand
  ([results](../results/claude-ai-quick-check-2026-12-27.md)) gives one reading per chat.
- **Cards can appear before Scout asks (known limitation).** In that check and its reruns, on
  0.5.4 to 0.5.7 (Sonnet 5.6 in Auto mode where the capture shows it), an Add or Connect card
  appeared before approval in at least 8 of the 9 Stripe and Linear chats where Scout loaded. The
  ninth (0.5.5 Stripe) has only a PDF export, which can't show a dismissed card, so its pass is
  inferred. A card also appeared in the one Linear chat where Scout did not load, so Claude can
  show these cards without Scout. On 0.5.6 the
  expanded steps show Claude loading Scout and then calling the tools that show the card itself
  ("Searched connector directory" for Linear, "Suggested a plugin" for Stripe, right after a step
  titled "Weighing whether a plugin card needs approval first"), although 0.5.6 forbids that in
  plain words. On 0.5.4 and 0.5.5 the skill still told Claude to search the connector directory.
  Why Claude went ahead is not known: the steps opened so far (0.5.7) hold only short titles,
  not reasoning. Three rewordings did not stop it, so it is documented rather than fixed.
  Nothing was added unless the user clicked. The 0.5.4 and 0.5.7 chats that asked which tools to add also showed
  cards of installed plugins and connectors, with Reconnect buttons.
- **"This codebase" can make Claude look through your lists.** When asked which tools to add for
  "this codebase" with none attached, Claude listed the user's GitHub repositories and checked
  the connected computer (0.5.4 and 0.5.7; on 0.5.7 that returned the home folder names) and
  searched past chats (0.5.7). It only read them, but the reply can name private repositories, so
  check it before you share it. Attaching or naming the codebase should make this unnecessary;
  that is not tested.
- **After a skipped connector, Claude can look elsewhere when Scout doesn't start.** On 0.5.5 and
  0.5.6, after the user skipped the Linear connector, Claude opened the built-in browser to read
  the same service without being asked; on 0.5.5 it also searched mail and drive. The rule
  against that sat in a section the skill tells Claude to skip on follow-ups. 0.5.7 moves it to
  section 4 and names the browser. In 3 retest chats with Claude Desktop connected or in use,
  Claude stopped after Skip in the 2 where Scout loaded. In the third, Scout was switched on but did not start, and
  Claude opened the browser and searched Gmail. So this looks like Claude's default behaviour,
  and 0.5.7 can only change it when Scout loads. Three chats are too few to give a rate.
- When its text was run inside Claude Code, with no hook, the skill ran in 29 of 90 substantive
  sessions with the default model and 63 of 90 with Opus.
- **The claude.ai start count is probably too high for other people.** The hand checks ran on the
  owner's own account, and claude.ai applies an account's personal instructions (**Settings**,
  **Instructions for Claude**) to every chat. That account very likely had an instruction telling
  Claude to use Scout first on real work and show its plan. It was there on 2026-12-28, and the
  owner recalls no change to those settings for weeks, but nobody recorded them during the tests.
  So the count shows how often Scout starts with that instruction. How often it starts in
  claude.ai without one has not been measured. The instruction could also change how Scout
  behaves once it runs. The point above is a more cautious guide: in Claude Code
  sessions with an empty configuration and no hook, an earlier version of this text (0.4.0) ran in
  29 of 90 sessions with Sonnet and 63 of 90 with Opus. The Claude Code figures should not be
  affected ([TEST_METHOD.md](TEST_METHOD.md)).
- **Scout may not start by itself in claude.ai.** The chat edition has no script and no hook, so
  it relies on Claude choosing the skill from its description. In the hand checks (0.5.4 to
  0.5.7) it started in 12 of the 13 scored chats that should start it. In the other one, a 0.5.7
  Linear chat with Scout switched on, it did not start, so none of its rules applied. That is too
  few chats to give a rate, and the count is probably too high (see the previous point). When Scout runs, the steps above the reply show "Loaded skill
  capability-scout" and the answer has a "Capability plan". If you don't see those, ask for it by
  name ("Use the capability-scout skill for this"); asking by name was not tested in claude.ai.

## Earlier results

- **Phase 1 (October 2026) is weak evidence.** Only one summary row per session survives; the
  transcripts were not kept. The skill text and the hook were changed between rounds after
  results were seen, and the same tasks were reused. The phase-1 hook fired only on prompts of 8
  or more words, and only 9 of the 96 sessions used a trivial prompt, so phase 1 says nothing
  reliable about false triggers.
- Later rows (versions 0.2.0 to 0.3.3) have the evidence quality written in their `notes`
  column.

## What it does not do

- It does not install, enable, connect or download anything by itself, and it does not take
  outward-facing actions without approval. In claude.ai it does not always ask before a card
  appears (see above). The skill instructions are advisory; since 0.4.7 the
  Claude Code plugin also registers `PreToolUse` `if`-filtered hooks on matching `Bash`
  install/download commands returning `permissionDecision: "ask"`. Your host's permission system
  remains the ultimate security boundary.
- It does not check that a recommended plugin or connector is safe or good. It reports what the
  marketplace lists and flags returned descriptions as untrusted data. Its "first-party" mark only
  means the source URL is exactly `https://github.com/anthropics/<repo>`; it is a hint, not a
  verified publisher identity.
- The install guard matches command text. Commands built at run time, scripts that install
  something, aliases, and tools other than `Bash` are not caught (see [HOOK.md](HOOK.md)).
- The hook's word rules are written for English. Other languages are not tested and are more
  likely to be missed.
- It adds cost. In the live test with the default model, the mean cost per substantive session
  was $0.059 without the plugin, $0.065 with the skill and the hook off, and $0.073 with the
  published default (+23.7%). With Opus: $0.135, $0.145 and $0.171 (+26.5%). See
  [`results/RESULTS.md`](../results/RESULTS.md#cost-by-model-and-arm).
- `scout-probe` and the hook require `python3` on **macOS, Linux, or WSL**. Native Windows
  (outside WSL) is not supported because state locking uses POSIX `fcntl` and Unix
  permissions.
