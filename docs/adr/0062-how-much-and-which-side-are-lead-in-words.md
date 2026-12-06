# 0062 — How much and which side are lead-in words

**Status:** Accepted. Built. Amends [0061](0061-describing-words-and-name-pairs.md).

## Context

"Strong backend experience with TypeScript" rated no evidence, even though the profile has
TypeScript work and the same posting asking for "Back-end development with Node.js and TypeScript"
rates TypeScript as coursework. The line is five words, so it is a short requirement and is rated
as one phrase. The parser already drops "Strong ... skills" and "Experience with" framing, but
"backend" is not one of the words it drops, so the whole phrase looked for a skill by that name.

Which side of the system a skill is asked for on is already decided elsewhere
([0041](0041-back-end-only-skills.md)): the parser records "typescript" as a back-end ask from the
same line, and the engine then counts only back-end work for a skill the profile marks as a back-end
gap. Only the lead-in of the wording was in the way.

Considered and rejected:

- **Add "backend" to the parser's filler words.** That rewrites the row to "TypeScript" for every
  posting, so the table no longer shows what the posting said.
- **Drop "full-stack" the same way.** Not approved. "Full-stack experience with X" can mean both
  sides at once, so it stays as written until a real posting shows it.
- **Leave it.** The line is an underclaim: the profile has TypeScript, and the back-end rule can
  already say how much of it counts.

## Decision

1. `skill_vocabulary.json` gains two approved lists. `lead_in_qualifiers` (strong, good, solid,
   proven, extensive, hands-on) say how much is wanted. `side_words` (backend, back-end, back end,
   frontend, front-end, front end) say which side. The "experience with/in/using/writing/building/
   developing" lead-in of ADR 0061 may now be preceded by one of each, so "Strong backend
   experience with TypeScript" is rated as TypeScript.
2. As in 0061, this applies only when the whole wording shows no evidence. It can lift a gap and
   never changes a wording that already shows evidence. The row keeps the posting's wording.
3. The back-end ask is untouched. "Strong backend experience with TypeScript" rates coursework
   ("other use is not back end"), and "Strong frontend experience with TypeScript" rates the
   front-end work as production.
4. The loader rejects a list that is not strings, so a bad entry fails at start-up.

## Consequences

On the 16 saved fixture postings, read against the author's current profile, no rating or row
changes. The author's 22 saved postings were not available when this was written, so the same
comparison on them is still to do; the likely effect is the same kind as 0061, a few single rows
moving from no evidence to the skill's own level and no rating moving. A back-end ask for a
front-end-only skill moves from no evidence to coursework. A word is added to either list by the author, as in 0061.
