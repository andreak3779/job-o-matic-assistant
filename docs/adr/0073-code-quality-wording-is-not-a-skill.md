# 0073 — Wording about code quality is not a skill

**Status:** Accepted. Built. Related to [0009](0009-skill-terms-from-sentence-bullets.md) and
[0063](0063-a-word-that-names-no-skill-does-not-carry-a-line.md).

## Context

"Clean, maintainable code" was split at its comma into two skills. "Clean" rated as a production
match, on the strength of the same word in an unrelated server task. "Maintainable code" rated as a
core gap, and the posting fell from Good to Stretch. "Clean code" on its own also read as a gap.
The longer sentence ("Track record of writing clean, maintainable, and well-documented code") was
already listed as not scored.

Considered and rejected:

- **Score it from SOLID, testing or code review evidence.** The line asks for a way of working
  shown over time. Coursework and portfolio work would then answer it.
- **Only stop the comma split.** The joined phrase names no tool, so it would be one 🔴 row.
- **Add the phrases to `soft_skill_phrases.json`.** It lists them under "Soft skill", and a new
  mix of the same words would need a new phrase each time.

## Decision

1. `skill_vocabulary.json` gains `quality_words` and `quality_nouns`.
2. A line made only of those words (with "and", "write", "writing") and naming no skill is not
   split. Under requirements it goes to "Required lines not scored". Under nice to have it is left
   out, as an optional sentence with no skill already is.
3. When a line is split and one piece is only a describing word, that piece is dropped. A leading
   describing word is also dropped from a piece when the rest names a skill.

## Consequences

The posting wording is still shown, and no rating row comes from an adjective. A line that mixes
these words with a noun outside `quality_nouns` ("Scalable, secure applications") is still rated
as before apart from the dropped adjective. A word is added to the lists when a real posting
shows it.
