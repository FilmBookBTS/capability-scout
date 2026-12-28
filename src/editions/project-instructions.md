# Instruction text for Capability Scout

Generated from `src/` to match the when-to-run and when-to-skip rules of Capability Scout {{var:version}}.

## ChatGPT: paste into each project's instructions (existing and new projects)

Project: three dots > project instructions. Project instructions override your global custom instructions inside that project, so this line has to go into every project, not only into custom instructions.

```
Before starting any substantive task in this project (a review, audit, debugging, test plan, research that feeds a decision, writing or rewriting, a multi-step build, a tool/plugin inventory query, or anything that reads from or uses a connected app), use @capability-scout first and show its short Capability plan, then do the task with what it picks. For a question or a request that only looks something up, run it only if the answer needs a judgement, several steps or a connected app. Skip it for quick facts, arithmetic, measurement/currency unit conversions, a quick look-up in one named file, short requests where I already named the tool to use, small edits and follow-ups on a task already assessed. Never install, connect, send, post, share or change settings without my approval of the specific item.
```

## ChatGPT: paste into custom instructions (chats outside projects)

Settings > Personalization > Custom instructions.

```
For substantive tasks (reviews, audits, debugging, test plans, research that feeds a decision, writing, multi-step builds, tool/plugin inventory queries, or anything using a connected app), use @capability-scout first and show its short Capability plan before doing the work. Skip it for quick facts and one-file look-ups, measurement/currency unit conversions, short requests where I already named the tool, and small edits. Never install, connect, send, post or change settings without my approval of the specific item.
```

## Claude Projects (claude.ai): paste into the project instructions

Useful when the chat edition (`chat-edition/capability-scout/SKILL.md`) is installed in your claude.ai account or project. In claude.ai tests, an Add or Connect card often appeared before Scout asked, whatever the instructions said; see `docs/LIMITATIONS.md`.

```
At the start of each substantive task (reviews, audits, debugging, tests, research, writing, multi-step builds, tool/plugin inventory queries, or anything using a connector), run the capability-scout skill first. If it recommends adding something, pause with only the Capability plan and ask; otherwise complete the task with the chosen specialists and open the final answer with the Capability plan block. Skip it for quick facts, unit conversions, one-file look-ups, named-tool requests, small edits and follow-ups. Never install, enable, connect, send, post or change settings without my explicit approval of the specific item.
```
