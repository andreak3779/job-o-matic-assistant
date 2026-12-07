# 0064 — A name used in older work is not shown as coursework; Linux and Unix are a choice

**Status:** Accepted. Built. Amends the tier order for the 🕰️ status and adds to the alternative
groups of [0021](0021-fit-rating-weights-core-requirements.md).

## Context

A skill named in the profile's skills list or gap list rated 🟡 "coursework or self-study" even
when the only real evidence was a paid role kept off the resume. The older roles are searched last,
so they were never reached. The list entry shows that the name is known, not that it was learned in
a course. A test required this order.

"Linux/Unix" also gave two requirements, one for each name, though a posting that writes it that
way accepts either.

Considered and rejected:

- **Search older roles before the coursework tiers.** On a line offering alternatives, older work
  for one name would then hide real coursework for another, and 🕰️ caps the rating at Good.
- **Make Linux and Unix the same skill.** Linux is Unix-like, not Unix. A posting asking for AIX or
  for Unix alone is asking for that.
- **Skip every word after a pair of names.** "Cloud", "virtual" and "physical" say what kind of
  hosting is wanted.

## Decision

1. A name that an older role mentions is left out of the coursework tiers, so it shows 🕰️. Another
   name on the same line with no older work can still be met by coursework. Current work, resolved
   gaps and portfolio projects still come first.
2. `linux` and `unix` form an alternative group: joined by "/" or "or" they are one requirement,
   joined by "and" they stay two.
3. In a short line, a bare "environments", "servers" or "systems" (also with "server" or
   "operating" before it) after a pair of alternatives does not stop them being read as a choice.

## Consequences

- A 🕰️ skill is not shown on the default resume and caps the rating at Good, so a rating that was
  Strong on such a "coursework" row can now be Good.
- A skill that has both a course and older work shows 🕰️.
- On the author's profile one vocabulary term changed from 🟡 to 🕰️, and none of the saved postings
  changed rating.
- "AWS/Azure cloud environments" still splits into two rows, as before.
