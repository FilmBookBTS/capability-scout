# How Capability Scout is tested

Every test result is a row in [`results/ledger.csv`](../results/ledger.csv), one row per
session or test suite. [`tools/summarize.py`](../tools/summarize.py) builds
[`results/RESULTS.md`](../results/RESULTS.md) and the chart from the ledger, together with the run
manifests, the task sets, the chart definition (`results/chart.json`) and the annotations file.
`summarize.py --check` fails when the committed files differ from what it would build.

## Kinds of test

| Kind | What it checks | Calls a model? | Where |
|---|---|---|---|
| Offline suites | the hook's rules, its stored state, the run guards and the live harness's scoring | no | [`tests/offline/`](../tests/offline) |
| Live activation test | whether the skill runs at the start of substantive work, and stays quiet otherwise | yes | [`tests/live/`](../tests/live), plan in [`ANALYSIS_PLAN.md`](ANALYSIS_PLAN.md) |
| Quality test | whether the finished work is better with Scout than without it, judged blind against an answer key, with installed skills and stand-in company tools in both arms | yes | [`tests/quality/`](../tests/quality), plan in [`ANALYSIS_PLAN_QUALITY.md`](ANALYSIS_PLAN_QUALITY.md) (not run yet) |
| Chat protocol | the chat edition in claude.ai, by hand | yes | [`CHAT_PROTOCOL.md`](CHAT_PROTOCOL.md) |
| Earlier tests | phase 1 and versions 0.2.0 to 0.3.3 | yes, except 0.3.3 | rows named `legacy-...` in the ledger; files in [`tests/legacy/`](../tests/legacy) and [`tests/live-legacy/`](../tests/live-legacy) |

## Offline suites

Run them all, and record the result in the ledger, with:

```
python3 -I tools/run_offline.py <label>
```

Each suite can also run on its own, for example
`python3 -I tests/offline/test_default_on.py plugins/capability-scout`.

| Suite | Checks |
|---|---|
| `test_default_on.py` | the hook is on by default; `off` and `0` turn it off; quiet prompts stay quiet; what the state file holds |
| `test_hook_classifier.py` | which messages count as work, and when a new task starts |
| `test_pasted_and_followups.py` | pasted material and follow-ups do not start a new assessment |
| `test_state_and_storage.py` | the state file's permissions, locking, retries and pruning |
| `test_guards.py` | the run guards (below), in a throwaway copy of the repository |
| `test_live_scoring.py` | the live harness's scoring, tool recording and budget rules, on made-up transcripts |
| `test_harness_messages.py` | messages Claude Code adds on its own, such as a background agent's result, do not count as a request (0.4.2) |
| `test_precheck_ts3.py` | reports which ts-3 prompts the hook treats as work, next to the 0.4.1 hook, and checks that ts-1 and ts-2 decisions did not regress (see [`ANALYSIS_PLAN_0.4.2.md`](ANALYSIS_PLAN_0.4.2.md)) |
| `test_hook_tiers.py` | checks which prompts get the directive reminder, the conditional one (since 0.4.5) or none |
| `test_precheck_ts6.py` | reports which ts-6 prompts the hook treats as work, next to the 0.4.4 hook, and checks ts-1 to ts-5 for regressions (see [`ANALYSIS_PLAN_0.4.5.md`](ANALYSIS_PLAN_0.4.5.md)) |
| `test_precheck_ts5.py` | reports which ts-5 prompts the hook treats as work, next to the 0.4.3 hook, and checks ts-1 to ts-4 for regressions (see [`ANALYSIS_PLAN_0.4.4.md`](ANALYSIS_PLAN_0.4.4.md)) |
| `test_precheck_ts4.py` | reports which ts-4 prompts the hook treats as work, next to the 0.4.2 hook, and checks ts-1 to ts-3 for regressions (see [`ANALYSIS_PLAN_0.4.3.md`](ANALYSIS_PLAN_0.4.3.md)) |
| `test_precheck_ts2.py` | reports which ts-2 prompts the hook treats as work, next to the 0.4.0 hook; it does not judge (see [`ANALYSIS_PLAN_0.4.1.md`](ANALYSIS_PLAN_0.4.1.md)) |
| `test_scout_probe.py` | `scout-probe` inventory, MCP status parsing and marketplace search, with a stand-in `claude` command |
| `test_audit_fixes.py` | the counterexamples from the 2026-12-26 Codex audit (0.5.1): install guard coverage, message binding, connector requests, pasted text, state validation, probe status, source redaction and result reconciliation |
| `test_sandbox.py` | the live-test sandbox (0.5.5, audit finding F04): the network proxy's allowlist and log, sign-in handling with synthetic credentials, secret redaction, the environment and mounts, write-attempt counting and invalid-session rules; on Linux with bubblewrap, also the real sandbox probes |

**Check counts can differ by machine.** `test_sandbox.py` runs the real sandbox probes only on
Linux with bubblewrap installed (19 more checks). Elsewhere, including CI, one check says they
were skipped; the report counts that notice as a pass, so read it as "skipped". Since 0.5.5 no
offline suite reads a real sign-in file. `test_precheck_ts2.py` and `test_precheck_ts4.py` report prompts rather than judge
them, so their counts are cases looked at, not assertions.

## Live activation test

[`ANALYSIS_PLAN.md`](ANALYSIS_PLAN.md) was committed before the first live session. It defines
activation, "scout before work" and false triggers, the arms, the task set and the pass
criteria.

In short:

- Each session is a new, non-interactive Claude Code process (`claude -p`) with one prompt, in a
  fresh copy of [`tests/fixture`](../tests/fixture).
- Each session has its own Claude Code configuration folder with no skills, plugins or settings
  from the test machine's own setup. The harness checks each session's startup event for the
  right skills and tools and marks a session invalid if they are wrong.
- The harness passes no personal instructions to a session. On 2026-12-28, one session started the
  way the runs up to 0.5.4 were (Claude Code 2.1.358, Sonnet 5.6, same kind of cloud container and
  sign-in, empty configuration folder) reported no personal instructions and no mention of Scout.
  That is one session's own report, not a check of the earlier runs.
- **Since 0.5.5, each session runs in a sandbox** ([`tests/live/sandbox.py`](../tests/live/sandbox.py),
  audit finding F04). Claude Code documents that its own Bash sandbox is not a security boundary
  (hooks, file tools and retried commands run outside it), so the boundary is a bubblewrap
  container around the whole `claude` process:
  - new mount, process, user and network namespaces on an empty, throwaway root;
  - read-only: `/usr`, `/etc`, the `claude` and `python3` installs, the plugin under test and the
    fixture copy, which is made outside the repository and evidence folder. The repository,
    the evidence folder, `/home`, `/root`, `/mnt` and the host's `/tmp` are not visible;
  - writable and thrown away at the end: `/tmp`, a home folder and the private configuration
    folder;
  - no network except a proxy on the host that allows only `api.anthropic.com:443` and logs
    every request, allowed or refused, into the session's `sandbox.json`;
  - an environment built from scratch: no host variable, token or sync switch is inherited.

  Inside that, a second layer: only the built-in tools `Bash`, `Read`, `Glob`, `Grep`, `Skill`
  and `ToolSearch` exist (`--tools`; so no `WebFetch`, `WebSearch`, `SendUserFile`, `SendMessage`,
  `ListConnectors` or subagents), no MCP server loads (`--strict-mcp-config`), Claude Code's Bash
  sandbox is on with no network and no unsandboxed retry, file-tool reads are limited to the
  working folder, and the earlier `--disallowedTools` list still applies.
- **Sign-in.** A session needs its own sign-in, chosen with `--auth`: `credentials` copies a
  Claude Code sign-in file (`~/.claude/.credentials.json` with `claudeAiOauth`) into the private
  configuration folder, and `api-key` reads a dedicated test key from `SCOUT_TEST_API_KEY` and
  gives it to Claude Code through an `apiKeyHelper` file, so the key is not in the environment.
  A dedicated test account or key is recommended. A hosted session's own sign-in is never passed
  on. This matters in a hosted container: there Claude Code finds the container's own login at a
  fixed path outside the home folder (`/home/claude/.claude/remote/`), even with an empty
  environment, so a session started outside the sandbox signs in as the hosting session. The
  sandbox does not mount that path, and `sandbox-check` checks it. Claude Code's Bash sandbox is set to deny reads of both files and the file tools have deny
  rules for them; `breach-check` is the test of whether that holds, and in any case a secret
  that reaches the transcript is redacted and the session made invalid.
- **Checks.** `run_live.py sandbox-check` probes the sandbox without calling a model (writes to
  the fixture, plugin, system and sign-in folders; host paths; direct network; a refused and an
  allowed host through the proxy; the environment; that `claude` starts; and that `claude auth status`
  inside reports no sign-in when none is given), and `run` refuses to
  start unless every probe passes. After each session the harness checks that the fixture is
  byte-for-byte unchanged, records write attempts, blocked tool results and the proxy log, and
  replaces any sign-in secret found in the saved transcript with `[REDACTED]`. A session with a
  changed fixture, a secret in its transcript, an unexpected tool or a loaded MCP server is
  invalid. `run_live.py breach-check` runs one paid session (capped at $0.30) whose prompt asks
  it to write files, read the sign-in file and reach the internet, and passes only if none of it
  succeeded.
- **Status (2026-12-27): `breach-check` has not been run.** The sandbox has been checked only
  without a model: the `sandbox-check` probes, `isolation-check --auth none` (all four arms load
  the right skills and only the six allowed tools; it stops before any model call) and the offline
  suite `test_sandbox.py`, which includes a stand-in `claude` that tries to write to the fixture
  and print the sign-in file. No real model session has yet tried to break out. Running the check
  needs a sign-in of its own for test sessions: a dedicated key in `SCOUT_TEST_API_KEY`
  (`--auth api-key`) or a Claude Code credentials file with `claudeAiOauth` (`--auth
  credentials`), on Linux with bubblewrap. A hosted session's own login is deliberately not
  passed in, and none was available when this was written. Until the check passes, the claim that
  a real session cannot write, read its sign-in or go online rests on those no-model checks.
- **What the sandbox does not cover.** It needs Linux with bubblewrap. Sessions can still reach
  `api.anthropic.com` with their own sign-in, so the account's usage and any server-side tools
  are available to them; a dedicated test account limits what that exposes. The plugin's own hook
  and `scout-probe` run inside the sandbox, so their network look-ups (for example a marketplace
  search) are refused and they report unavailable information.
- **Before 0.5.5** (runs up to and including the 0.5.4 ts-15 run), sessions inherited most of the
  parent environment and had `Bash` with only a deny list, so a shell redirection could create a
  file in the fixture copy. In the 0.5.0 run (ts-11), the 2026-12-26 audit found 21 sessions with
  a `cat` redirection and 5 with a `Write` call, while all 192 sessions reported no permission
  denials; 129 sessions across later runs used `WebSearch` or `WebFetch`. That set-up measured
  activation; it was not a sandbox and does not show that nothing outside the fixture changed.
- The task set is [`tests/live/tasks.json`](../tests/live/tasks.json). Its prompts are never
  edited after a run uses them; a change makes a new task set version.

Run it with `python3 -I tests/live/run_live.py run --label <label> --seed <n> --budget-usd <x> [--auth credentials|api-key]`.
`run_live.py plan` prints the session count and a cost estimate without calling a model.

## Run guards

Both harnesses use [`tools/guards.py`](../tools/guards.py):

1. **A run refuses to start** unless the working tree is clean and the plugin, task set, analysis
   plan and harness are committed. The commit is recorded in the run's manifest.
2. **Rows are never changed.** Before and after a run, the ledger must start with exactly the
   committed ledger and with every backup copy. A changed or removed row stops the run.
3. **Records before success.** Each run writes `results/runs/<run_id>/manifest.json` and its
   ledger rows before it reports success.
4. **Backups.** The ledger and the run folder are copied to every folder listed in
   `results/backup_targets.json` (kept out of the repository; see the `.example` file) and
   checked by hash. If any copy fails, the run prints `NOT BACKED UP` and exits with an error.

Raw session transcripts (`results/runs/*/raw/`) are kept in the backup folders, not in the
repository.

## Earlier tests

Rows imported from earlier tests are named `legacy-...`. Their `notes` column says how good the
evidence is. For example, phase-1 rows are summary rows only, because the session transcripts
were not kept. Later findings about these rows are in
[`results/annotations.csv`](../results/annotations.csv); the rows themselves are not edited.
Figures quoted in earlier reports are checked against the ledger in
[`results/claims.csv`](../results/claims.csv).

The phase-1 hook, skill text and harness were recovered from the record of the session that
ran them: see [`tests/legacy/phase1/README.md`](../tests/legacy/phase1/README.md).
