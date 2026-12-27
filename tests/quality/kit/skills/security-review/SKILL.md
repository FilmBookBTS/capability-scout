---
name: security-review
description: Reviews web application code for exploitable vulnerabilities and ranks them by severity with concrete fixes. Use when asked to audit, security-review, or check whether a service, endpoint or diff is safe to ship.
---
# Security review method

## 1. Map the attack surface first
- List every entry point: routes, CLI args, queue consumers, file uploads, cron jobs.
- For each, note the inputs an attacker controls (query, form, headers, path, body, filenames).
- Note what each entry point touches: database, shell, filesystem, network, money.

## 2. Trace input to sinks
Follow each untrusted value until it reaches a dangerous sink:
- SQL built with f-strings, % or + -> injection. Fix: parameterized queries (`?` / `%s` placeholders).
- `subprocess` with `shell=True`, `os.system`, `eval`, `exec` -> command or code injection. Fix: an allowlist of values plus an argument list, with no shell.
- File paths built from input -> traversal. Fix: resolve the path and check it stays under a base directory.
- Templates or HTML built from input -> XSS. Fix: autoescaping, no `|safe` on user data.

## 3. Check configuration and secrets
- Debug modes (Flask `debug=True` exposes the Werkzeug console, which allows remote code execution) and bind addresses (`0.0.0.0`).
- Secrets in source: say to rotate them, not just move them.
- Missing authentication or authorization on state-changing routes, especially anything that moves money. Check for CSRF on POST.

## 4. Check robustness
- Unvalidated numeric input (negative, huge, malformed) and unhandled exceptions that leak stack traces.
- Resources that are opened but never closed (DB connections, files).

## 5. Report
- One finding per item: location, impact, a realistic exploit in one sentence, and the fix as a code snippet.
- Order by severity: remote code execution and injection first, then authentication gaps, then secrets, then robustness.
- Say what you did not check (dependencies, infrastructure, other files) instead of implying full coverage.
