# 0057 — A role can carry its own LinkedIn bullets

**Status:** Accepted. Built. Amends [0018](0018-visibility-declared-in-the-model.md) only by adding one public field.

## Context

LinkedIn limits one experience entry to 2,000 characters. The resume bullets for a long role are
over that. The LinkedIn generator trims them (fewest pinned skills first, then the shortest), and
the trimmed result can drop a bullet the author wants, such as a security bullet. The author
shortened four roles by hand in the draft instead, and the next regeneration overwrote the draft
file with the trimmed version, so the hand edit had to be redone each time.

Considered and rejected:

- **Keep editing the draft file by hand.** It is lost on every regeneration.
- **Put the shortened text in the skill's templates.** The skill files are in this public repo and
  must not hold career text.
- **Teach the trimmer which bullets to protect.** It guesses; the author knows.

## Decision

1. A role in the profile may have an optional list, `linkedin_bullets`. It is a public field, like
   the role's resume bullets.
2. When it is present, the LinkedIn generator's Step 3.5 uses it as written for that role. When it
   is empty, the generator trims the resume bullets as before.
3. `profile validate` reports an error when a role's `linkedin_bullets` are longer than 2,000
   characters, counted the way the draft counts them (`- ` before each bullet, joined by new lines).
   If a list gets past that check anyway, the generator still trims it and warns, naming
   `linkedin_bullets`.

Nothing checks that the LinkedIn bullets still agree with the resume bullets. They are the author's
text, and they are edited in the vault when the role changes.

## Consequences

The profile's stored format gains one optional field, so an older copy of the code cannot read a
profile that uses it. The hand-shortened LinkedIn text now lives in the private vault, with the rest
of the career text, and a regenerated draft keeps it.
