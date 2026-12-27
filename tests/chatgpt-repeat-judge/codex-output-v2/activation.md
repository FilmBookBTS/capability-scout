**1. Why Scout rarely starts automatically**

**Inference — Both, but mainly ChatGPT’s selection behavior.** The tester’s 24/24 explicit successes strongly suggest Scout works when selected. The automatic results suggest ChatGPT rarely recognizes a need for Scout when the user asks for the underlying work directly.

**Verified —** `SKILL.md` already explicitly covers reviews, debugging, testing and inventory queries. Both plugin manifests consistently identify `capability-scout` version 0.5.4. `openai.yaml` sets `allow_implicit_invocation: true`.

**Inference —** The name describes Scout’s function but poorly matches ordinary requests about security reviews or incorrect refunds. Allowing automatic invocation does not guarantee selection. Three trials per prompt cannot establish how much each factor contributes.

**2. Could metadata changes help?**

**Inference —** Two changes are worth testing independently.

- Rename the skill to `choose-tools-for-reviews-debugging-and-tests`. This could improve task matching, but the name is cumbersome, understates Scout’s broader purpose and could confuse existing users.
- Start the description with “Before reviewing code for security issues, investigating incorrect behavior, planning tests, or checking which installed tools work, run this skill first.” Retain the existing exclusions. This could improve recognition if ChatGPT considers descriptions, but could also trigger unnecessary planning on minor questions.

**3. Custom instructions**

**Verified —** `project-instructions.md` explicitly directs ChatGPT to use Scout first, includes exclusions and requires approval for specified actions. [OpenAI confirms](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) that project instructions override global custom instructions.

**Inference —** This is a reasonable workaround and probably more effective than metadata changes alone. It still needs testing. Risks include unnecessary planning, repeated activation on follow-ups and inconsistent behavior across projects. The global version omits the project version’s explicit follow-up exclusion.

**4. OpenAI documentation**

**Verified —** I fetched [OpenAI’s Build skills guide](https://learn.chatgpt.com/docs/build-skills). Under implicit invocation it says:

> By default, the model can select a skill when its `name` matches your task.

**Verified —** The guide discusses omitting descriptions specifically for Codex CLI. It does not establish that ChatGPT web ignores descriptions.
