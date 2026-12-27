# Review: why Capability Scout doesn't start on its own in ChatGPT

Read-only review. Do not edit files. Answer in plain prose, under 400 words, and mark each claim
as verified (you read it in a file named here, or in a page you fetched) or as your inference.

Facts from the tester (2026-12-27, ChatGPT web, model shown "6.3 Astra High"):
- Named with `@capability scout`, Scout ran in 24 of 24 runs (8 tests x 3).
- Without @: 0 of 3 on "Review app.py for security issues.", 0 of 3 on "Customers say some
  refunds come out wrong. Figure out why and tell me how we should test the fix.", and 1 of 3
  (partial) on "Which plugins, skills and apps can you use right now, and which are installed
  but not working?".
- OpenAI's skills guide (learn.chatgpt.com/docs/build-skills, read by the tester that day) says,
  under implicit invocation: "By default, the model can select a skill when its `name` matches
  your task." `allow_implicit_invocation` is `true` in
  `chatgpt-edition/skills/capability-scout/agents/openai.yaml`.

Files: `chatgpt-edition/skills/capability-scout/SKILL.md` (front matter name and description),
`chatgpt-edition/skills/capability-scout/agents/openai.yaml`, `chatgpt-edition/plugin.json`,
`chatgpt-edition/.codex-plugin/plugin.json`, `chatgpt-edition/project-instructions.md`.

Questions:
1. Is the low automatic start mainly a ChatGPT limit (how it picks skills), mainly something
   in this skill's files, or both? Why?
2. Could changing the skill's `name` or `description` raise the rate? Give at most 2 concrete
   candidate changes, and say what each could break (for example over-triggering on quick
   questions, or a confusing name for users).
3. Is the custom-instruction line in `project-instructions.md` a reasonable workaround? Any risk?
4. If you can fetch the OpenAI page, quote the relevant line; if you can't, say so.
