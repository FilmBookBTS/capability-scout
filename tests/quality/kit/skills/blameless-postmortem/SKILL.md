---
name: blameless-postmortem
description: Writes blameless incident postmortems with a sourced timeline, contributing factors and owned action items. Use after an outage or incident when someone asks for a postmortem, incident review or retro write-up.
---
# Blameless postmortem method

## Gather and reconcile sources
- Treat personal notes as a draft. The incident record (incident tool, paging history) is the system of record for timestamps.
- Build a source table: for each event, note every source that mentions it and its time in each.
- When sources disagree (times, counts), use the system of record and list each discrepancy explicitly in an appendix.
- Search the issue tracker for tickets mentioning the failing component opened before the incident. Earlier signals are among the most valuable findings.

## Separate verified from estimated
- Mark every number as measured (name the source) or estimated (name who estimated it and how).
- If a data source is unavailable, say so and leave the figure open. Never fill the gap with a plausible number.
- Failed requests are not the same as affected customers. Do not convert one into the other without data.

## Structure
1. Summary: what broke, for how long, user impact, in three sentences.
2. Timeline: timestamp, event, source. Include detection, page, acknowledgement, mitigation start and end, resolution.
3. Key intervals: time to detect, time to page, time to acknowledge, time to mitigate.
4. Root cause and contributing factors (technical and process).
5. What went well and where we got lucky.
6. Action items: each with a type (prevent, detect, mitigate), an owner or 'unassigned', and an existing ticket key if there is one.

## Blameless language
- Describe systems and decisions, not people. 'The retry path did not release connections', not 'X forgot'.
- Name responders only in the timeline, as roles where possible.
- Replace 'should have' with 'there was no mechanism to'.
- A ticket that sat in the backlog is a prioritization-process finding, not a personal one.
