# 0066 — An unread posting is not a Pass

**Status:** Accepted. Built. Amends [0021](0021-fit-rating-weights-core-requirements.md).

## Context

When no required skill was found, the rating was Pass with "No required skills provided". A Pass
reads as "you do not fit" and cannot be confirmed past, so a parser miss could make the user drop a
suitable job. [0065](0065-headings-made-of-skills-words.md) fixed one such miss; others remain, and
there will always be some.

Considered and rejected:

- **Keep Pass and reword the message.** The rating word is what gets read.
- **Show the new rating but still refuse documents.** The user can read the posting; the tool
  cannot.
- **Guess skills from the whole text.** Company blurbs and benefits would be scored as
  requirements.

## Decision

A posting with no required skill is rated **Couldn't read**. The gate holds its documents until the
user says yes (`confirm_gaps`), as it already does for a thinly read posting
([0037](0037-a-thin-read-needs-the-users-yes.md)). A location Pass stays a Pass.

## Consequences

- Pass now always means the tool read the requirements, or a location rule was broken.
- Documents confirmed past this rating are not tailored to any requirement.
- Text that is not a job posting also gets this rating; it was already refused until now and still
  needs a yes.
