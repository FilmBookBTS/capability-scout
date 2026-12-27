---
name: release-notes
description: Turns changelogs and merged work into customer-facing release notes with an honest known-issues section. Use when preparing notes for a version release, an upgrade guide or a what's-new page.
---
# Release notes style guide

## Before writing
- Read the changelog, then check each entry against the code or ticket. Do not repeat claims you cannot support. Flag them to the author instead.
- Search the tracker for open bugs touching features in this release. These go in Known issues.
- Look for anything that should block the release (security flaws, data loss). Raise it privately with the author. Never describe how to exploit it in public notes.

## Voice
- Write for the customer: say what they can now do, not what the code does. 'You can export orders as CSV or JSON', not 'Added export endpoint'.
- Use present tense, active voice and second person. No marketing adjectives ('powerful', 'seamless').
- One idea per bullet, under about 25 words.

## Structure
1. Version and date (leave the date as TBD if it is unknown; never guess).
2. Highlights: one to three items, only if they are genuinely notable.
3. New, Improved, Fixed, in that order.
4. Breaking changes and upgrade steps, if any, with exact actions.
5. Known issues: symptom, who is affected, and a workaround if there is one. Reference the ticket ID only for internal versions.

## Accuracy rules
- Never invent version numbers for dependencies. 'Updated Flask' is fine if the target version is unknown.
- A fix is listed as Fixed only if the code shows it.
- If a feature ships with a known defect, list the feature and the defect together.
- Internal-only changes (refactors, CI) are left out of customer notes.
