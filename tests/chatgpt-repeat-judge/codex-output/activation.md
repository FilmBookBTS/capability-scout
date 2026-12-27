**1. Why Scout rarely starts automatically**

**Verified.** OpenAI’s [Build skills guide](https://learn.chatgpt.com/docs/build-skills) says, “By default, the model can select a skill when its `name` matches your task.” It also says ChatGPT reads the full `SKILL.md` instructions after selecting a skill.

**Verified.** `openai.yaml` enables implicit invocation. Both plugin manifests consistently identify `capability-scout` and describe its purpose. The `SKILL.md` description already covers reviews, debugging, tests and capability inventories.

**Inference.** Both factors contribute, with ChatGPT’s selection mechanism the likelier primary limitation. Scout performs a preliminary step across many unrelated tasks. Its name conveys little connection to reviewing code or investigating incorrect refunds. The tester’s 24/24 explicit successes support a selection problem over an installation problem. The small automatic sample cannot establish the exact cause or relative contribution.

**2. Could metadata changes help?**

**Verified.** OpenAI specifically documents omission of descriptions from the initial skill list for recent Codex CLI versions. The guide does not establish whether ChatGPT web behaves identically.

**Inference.** I would test these two changes separately.

- Rename the skill to `select-tools-for-reviews-debugging-and-research`. This could improve task matching but confuse users, weaken recognition and underrepresent writing and other supported work.
- Start the description with “Before reviewing code, investigating bugs, planning tests, researching decisions or checking available tools, select the best working skills, plugins and apps.” Retain the existing exclusions. This could improve matching if ChatGPT considers descriptions, but might trigger unnecessarily on simple questions about those subjects.

**3. Custom instructions**

**Verified.** `project-instructions.md` explicitly directs ChatGPT to use Scout first, with exclusions. Its global version omits the project version’s follow-up exclusion. [OpenAI confirms](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) that project instructions override global custom instructions.

**Inference.** Yes, this is a reasonable workaround and my preferred first experiment. It supplies the missing connection between ordinary work and Scout. Risks include repeated assessments, unnamed capability plans and extra latency. An `@` reference in saved instructions might also behave differently from selecting Scout directly in a prompt. Test that distinction before relying on it.
