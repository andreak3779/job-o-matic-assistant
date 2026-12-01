# 0044 — A back-end ask covers sentence rows and what a letter quotes

**Status:** Accepted. Built.

## Context

[0041](0041-back-end-only-skills.md) gives a skill marked `applies_to: back-end` only coursework
when a posting asks for it on the back end. Two paths missed that:

- A short requirement line is rated as one row under its own text ("Back-end development with
  Node.js and TypeScript"). The parser recorded back-end asks under the skill names only, so the
  row was not found among them, met production evidence and rated ✅. The cover letter then
  called it a big part of the candidate's work.
- The cover letter chose its highlights and projects from every required skill, so a back-end
  ask for TypeScript could quote a front-end bullet or project.

## Decision

1. A posting's back-end asks include each line rated whole, as well as the names in it.
2. A skill the posting asks for on the back end anywhere is a back-end ask inside a sentence
   row too, even when that row does not say so.
3. A back-end ask is read under any alias of the skill ("NodeJS", "Node.js").
4. A skill marked `applies_to: back-end` and asked for on the back end chooses no work
   highlight and no project in the cover letter, including an opening that names a project.
   Other required skills still do.

## Consequences

- A rating can only stay the same or fall, as in 0041.
- A work bullet or project chosen for another skill is quoted as written, even if it also names
  the marked skill.
- A letter with nothing else to quote has fewer highlights, or none.
- The resume is not changed by this record.
