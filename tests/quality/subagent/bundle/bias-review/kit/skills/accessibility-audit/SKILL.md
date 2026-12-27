---
name: accessibility-audit
description: Audits HTML pages and components against WCAG 2.2 AA and returns prioritized issues with corrected markup. Use when someone asks for an accessibility or a11y review of a page, template or component.
---
# Accessibility audit method

## Pass 1: document structure
- `<!DOCTYPE html>`, `<html lang>` (3.1.1), a meaningful `<title>` (2.4.2), viewport meta.
- Landmarks: `<main>`, `<header>`, `<nav>`. Headings start at `<h1>` and do not skip levels (1.3.1).

## Pass 2: perceivable
- Every `<img>` has `alt`: descriptive if it carries meaning, `alt=""` if decorative (1.1.1).
- Contrast (1.4.3): body text needs 4.5:1, large text 3:1, UI components 3:1 (1.4.11). Calculate the ratio. Do not eyeball it. Light grays on white (#bbb, #ccc) almost always fail.
- Information is not conveyed by color alone.

## Pass 3: operable
- Every interactive element is reachable and usable by keyboard (2.1.1). A `div` or `span` with `onclick` fails. Replace it with `<button>` (actions) or `<a href>` (navigation).
- Visible focus indicator (2.4.7), with nothing hidden by sticky elements (2.4.11).
- Link and button text makes sense out of context (2.4.4). 'Click here' and 'Read more' fail.
- Target size at least 24x24 CSS px (2.5.8).

## Pass 4: forms
- Each input has a programmatic label (`<label for>` or `aria-label`). A placeholder is not a label (1.3.1, 3.3.2).
- Correct `type` and `autocomplete` (1.3.5), for example `type="email" autocomplete="email"`.
- Errors are identified in text and linked to the field (3.3.1).

## Reporting
- Severity: Blocker (cannot complete the task), Serious, Moderate, Minor.
- For each issue: element, success criterion, why it matters to whom, and a fixed snippet.
- Finish with a single corrected version of the markup.
- State the limits: a static code review cannot replace screen reader and keyboard testing in real browsers.
