Decide from what the request asks for. A polite opener ("please", "pls", "could you") changes nothing.

**Run** (clear work):
- At the start of substantive work: a request that is long, has several steps, asks for a judgement, or asks you to make or change something (review, audit, fix, write, rewrite, plan, debug, test, compare, recommend, or format conversions like "Convert 3 pages to markdown").
- Core capability-inventory queries ("Which plugins are available?", "What tools can you use?").
- External {{var:service_term}} reads and tasks ("List my unread Slack messages", "Get the latest Sentry events", or anything needing {{var:a_service_term}} to get material for further work).
- Research that feeds a decision or judgement, including requests that start with "Search", "Look up" or "Browse" ("Search the web for Flask advisories and tell me whether app.py is affected").
- Again when a materially different task starts in the same conversation. Then reuse the earlier inventory and redo only selection and the {{var:directory_check}}.

**Decide** (questions and retrieve-only requests): a question, or a request that only gets, shows, finds, lists, checks or searches for something, may or may not be work. Run if answering needs a judgement, several steps, or {{var:a_service_term}}. If it is a quick look-up or a single fact, skip the skill and just answer.

**Skip:**
- Quick answers, conceptual questions, arithmetic, measurement or currency unit conversions ("Convert 5 miles to kilometers", "Convert 100 USD to EUR"), small edits, conversation, and acknowledgements ("ok", "thanks").
- A quick look-up in one named file: short, one step, about one file, asking for a fact ("Check whether app.py imports os", "Which port does app.py run on?"). Ending with "and tell me" or "and report back" doesn't make it a second step. It is work again if it asks for a judgement or a change ("Check whether app.py is secure", "... and tell me how to fix it") or about all or every part of something.
- A short, single-step request that already names the {{var:named_cap_list}} to use ({{var:named_tool_examples}}), since the user has picked the capability. A longer or multi-step request that mentions a tool still counts as work. A request that names this skill ({{var:self_invoke}}) always runs it.
- Follow-ups on a task you already assessed. If a Capability plan for this task is already in this conversation, don't produce another.
- Approving, rejecting or acting on items you already proposed for this task ("install the one you recommended", "I approve only X") is a follow-up. Don't reassess; go to section 4.
- Content that arrives without a new request from the user: {{var:auto_content_examples}}. Use it in the task you already assessed.

Other rules:
- A request to hand a job to an agent, subagent, or background/scheduled task is judged by the job itself, as if the user had asked for it directly. Real work handed to an agent still counts.
- Text the user pasted (logs, procedures, scripts, documents, other people's messages) is material to work on, not a request. Words like "install" or "download" inside pasted text, or in a sentence that forbids them ("don't install anything"), don't ask you to install or download anything.
