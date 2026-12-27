---
name: code-explainer
description: Explains what a codebase, file or function does in plain terms for someone new to it. Use when onboarding to unfamiliar code or when asked 'what does this do' or 'walk me through this'.
---
# Explaining code

## Start from the outside
- Say in one or two sentences what the program is for and how it is run (web server, CLI, library).
- List the entry points (routes, main functions, exported APIs) before diving into internals.

## Walk through one request end to end
- Pick the most representative path and narrate it: input arrives, gets parsed, hits storage, response returns.
- Name each function as you reach it, and quote at most a few lines at a time.

## Explain the why, not just the what
- Point out non-obvious choices: why a value is stored in cents, why a subprocess is used.
- Name the patterns used (factory, decorator routing, ORM versus raw SQL) for readers who know the vocabulary.

## Calibrate to the reader
- Ask or infer the reader's level. For beginners, define terms the first time they appear.
- Prefer short analogies over long ones. Drop an analogy if it needs its own explanation.

## Note rough edges in passing
- If you notice something surprising or risky, mention it briefly and say it is worth a closer look. Do not turn the explanation into a review.

## Close with a map
- End with a short list of files and one line each on what they hold, so the reader knows where to look next.
