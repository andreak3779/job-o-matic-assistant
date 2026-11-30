# 0042 — Rudimentary production use is not production evidence

**Status:** Accepted. Built.

## Context

Any production bullet naming a skill met any requirement naming it (✅), however slight the work.
A bullet that is true, and worth keeping on the resume, could rate a skill as production
experience and let a cover letter call it hands-on experience, while the profile's own gap note
said otherwise. The engine matches words, so it cannot tell how deep the work went.

## Decision

1. A genuine gap may be recorded with `production_use: rudimentary`:

   ```yaml
   - skill: Python
     severity: genuine
     evidence: portfolio
     production_use: rudimentary
   ```

2. For such a skill, employment does **not** count: not production bullets, not resolved framing
   gaps, not legacy roles. Portfolio projects count, then coursework, whose evidence says
   "production use is rudimentary". This holds for every ask, unlike the back-end scope of
   [0041](0041-back-end-only-skills.md), which also sets portfolio work aside.
3. A choice stays a choice: "Python or C#" is still met by C#.
4. Only a genuine gap without production evidence can carry it; anything else is rejected
   ([0007](0007-fail-loud-on-malformed-input.md)).
5. The resume is unchanged: the bullet stays as written.
6. The owner decides which skills carry it. Nothing infers it from the wording of a bullet or a
   note, as in [0039](0039-overview-only-skills-are-not-evidence.md).

## Consequences

- A rating can only stay the same or fall, and only for postings naming a marked skill.
- The mark covers the skill in every role. Remove it when there is more than slight work to show.
- Other skills named in the same bullet are read as before.
- A vault using the new field cannot be loaded by an earlier version of the tool.
