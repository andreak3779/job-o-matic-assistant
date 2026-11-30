# 0041 — A skill can be a gap on the back end only

**Status:** Accepted. Built. Amended by [0044](0044-back-end-asks-in-sentences-and-quotes.md).

## Context

Any production bullet naming a skill met any requirement naming it (✅). Some skills are used on
both sides: Node.js and TypeScript in a bullet about an Angular front end and its tooling met
"Backend development using Node.js and TypeScript", and a posting built on that stack rated Good.
The engine matches words, so it cannot tell which side a bullet is about.

## Decision

1. A genuine gap may be recorded with `applies_to: back-end`:

   ```yaml
   - skill: Node.js / TypeScript
     severity: genuine
     evidence: course
     applies_to: back-end
   ```

2. When a posting asks for such a skill on the back end, production bullets, portfolio projects,
   resolved framing gaps and legacy roles do **not** count. Coursework does (🟡), and the evidence
   says "other use is not back end". For every other ask the gap changes nothing.
3. A posting asks for the back end when:
   - its title says back end or server side, and not front end, client side or full stack (every
     skill is then a back-end ask); or
   - a sentence, or a part of one between semicolons, says so in the same way (the skills named
     there are back-end asks).
4. A choice stays a choice: "Node.js or C#" is still met by C#.
5. Only a genuine gap without production or portfolio evidence can carry it; anything else is
   rejected ([0007](0007-fail-loud-on-malformed-input.md)).
6. The owner decides which skills carry it. Nothing infers it from the wording of a bullet, as in
   [0039](0039-overview-only-skills-are-not-evidence.md).

## Consequences

- A rating can only stay the same or fall, and only for back-end asks naming a marked skill. The
  names shown on a "some of" row can change when its best evidence changes.
- A "Backend" sub-heading above a list is not read; the line itself, or the title, must say it.
- A full-stack posting is not a back-end ask unless a sentence names the back end alone.
- A back-end use of a marked skill (for example in one project) does not count either. Remove the
  mark when there is back-end work to show.
- A vault using the new field cannot be loaded by an earlier version of the tool.
