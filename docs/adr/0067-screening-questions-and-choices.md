# 0067 — Screening questions list years; "either … or" is a choice

**Status:** Accepted. Built. Amends [0021](0021-fit-rating-weights-core-requirements.md) and
[0064](0064-older-work-is-not-coursework.md).

## Context

One real posting was rated Pass although every requirement had evidence:

- "either Linux or macOS" was scored as two requirements.
- Job boards add screening questions, "Name: N years (preferred)". When the name was a known skill,
  the text after the colon was dropped, "(preferred)" with it, so an optional skill became required.
  When it was not ("Software Development: 7 years"), the whole phrase was searched for as a skill.
- "a high degree of initiative" was listed as an education requirement.

## Decision

- "either" before two names makes the "or" between them a choice, whatever kind the names are.
- macOS joins Linux and Unix as a choice.
- A "Name: N years" line is read as a screening question. Its years are listed as a soft
  requirement. Only skills the name holds are scored, optional when marked "(preferred)"; a
  bracketed list is a choice, and a skill already required is not counted again as a nice-to-have
  (nor is a choice with an option already required on its own).
- A screening question is always a line of its own: it is never joined to the line above as wrapped
  text, and its "(preferred)" never opens a section.
- "high / certain / significant … degree of" is an amount, not a qualification.

## Consequences

- Nice-to-have counts drop where screening questions repeated requirements, so a posting needs its
  own optional skills to reach Strong.
- The years are never compared with the profile; the user checks them.
