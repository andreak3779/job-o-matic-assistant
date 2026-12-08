# 0065 — A heading made of skills words opens the requirements

**Status:** Accepted. Built.

## Context

A posting whose requirements sat under "Knowledge And Skills" had nothing read as required, so it
rated Pass with "No required skills provided". A Pass cannot be confirmed past, so no documents
could be generated for it. "Skills", "Technical Skills", "Skills and Experience" and "Education and
Experience" failed the same way: only a bare "Experience" heading was recognised.

Considered and rejected:

- **Any heading holding "skills" or "experience".** "Skills you will gain" is not a requirement.
- **A bare "Education" heading.** It can open a list of training the employer offers.

## Decision

A heading made only of knowledge, skills, abilities, experience and education words (optionally
technical, required, relevant or professional, joined by commas, "and", "&" or "/") opens the
requirements list. "Education" alone does not. Inside a nice-to-have list such a line is a
subheading of that list.

## Consequences

- On the author's saved postings, a dozen of several hundred files changed: most had rated Pass
  with nothing read. One that was already read gained its technical skills list and moved from Good
  to Worth a try.
- A posting whose requirements are still not found rates Pass as before.
