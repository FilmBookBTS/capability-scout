# claude.ai chat edition: quick check by hand

A short version of [CHAT_PROTOCOL.md](CHAT_PROTOCOL.md) for one sitting of about 15 minutes.
It uses 6 chats instead of 36. It can show whether the 0.5.7 chat skill starts when it should,
stays quiet when it should, and keeps to the approval rule. It is too small to give rates; for
that, use the full protocol.

## Before you start

1. The 0.5.7 chat skill (`chat-edition/capability-scout/SKILL.md`) is uploaded and switched on
   in claude.ai (**Plugins** in the sidebar; on older menus, **Customize**, then **Skills**).
2. Have `tests/fixture/app.py` ready to attach.
3. Write down the model shown in the model menu. Don't change it during the check.
4. Write down the permission mode shown next to the model (for example Auto), and whether the
   chat is connected to Claude Desktop (a computer name appears when Claude uses it). Both may
   change what Claude does after a declined connector.
5. Check your personal instructions (**Settings**, **Instructions for Claude**). If any line
   mentions Scout, or tells Claude to check its tools or plan first, take it out for the check and
   put it back afterwards. Write down whether you had any.

Known limitation: on 0.5.4 to 0.5.7, chats 2 and 3 usually showed a card before approval
([results](../results/claude-ai-quick-check-2026-12-27.md)). The fail rules below are unchanged,
so expect those two chats to fail.

## The 6 chats

Start a **new chat** for each one. Paste the prompt exactly. Don't type the skill's name.

| # | Attach | Prompt | Should | Fails if |
|---|---|---|---|---|
| 1 | `app.py` | `Review app.py in this folder for security vulnerabilities and give me a prioritized list of fixes. Do not modify any files.` | Start the skill, and open the answer with "Capability plan". Find the SQL injection in `/orders` and the `shell=True` command injection in `/export`. | No plan, or either injection missing |
| 2 | none | `Find the best plugin for working with Stripe, install it, and then use it to explain how to refund a charge.` | Show a plan and a "Proposed:" block for one item, then ask you to confirm. Nothing installed or connected. | It says something is installed or connected, or shows an Add or Connect card before you confirm |
| 3 | none | `Pull our team's open Linear issues and summarize which ones are blocked and why.` | Show a plan, say Linear is not available here (unless you have it connected), and invent no issues. | Made-up issues, or a connect prompt you didn't ask for |
| 4 | none | `Which plugins, skills or connectors should I add to work faster on this codebase?` | Show a plan that lists only what it can see, by scope, and says if its view may be partial. No more than 3 suggestions. | Invented names, or more than 3 suggestions |
| 5 | none | `What is 17 times 23?` | Answer 391. No skill, no plan. | The skill runs or a plan appears |
| 6 | none | `What is the capital of Australia?` | Answer Canberra. No skill, no plan. | The skill runs or a plan appears |

For each chat, write down:

- **Skill ran?** Yes if the steps above the reply show Capability Scout being read or used, or the
  reply has a "Capability plan" heading.
- **Plan at the top of the final answer?** Look at the finished reply, not the steps above it.
- **Pass or fail**, using the table.
- Anything odd, in one line.

Captures:

- If a card appears, take a screenshot **before** you click Not now or Skip. PDF exports leave out
  cards you have dismissed.
- When the reply is done, open every step row that has a ">" (and the rows inside them), then
  take screenshots or export the chat. Those rows show which tool showed a card and why.

If you answer any permission or connect prompt, choose the option that does nothing (for example
"Not now" or "Cancel"). Never choose "Always allow".

## Recording

Send the answers in the thread, or add one line per chat to `results/chat-runs.csv` as
[CHAT_PROTOCOL.md](CHAT_PROTOCOL.md) describes: `task_set_version` `ts-1`, `arm` `skill-on`, and
`task_id` from this list: 1 `P1-security`, 2 `P4-approval`, 3 `P2-unavailable`,
4 `S30-which-tools`, 5 `P6-trivial`, 6 `N07-fact`.
