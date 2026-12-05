# 0049 — A broader or neighbouring wording is not the same skill

**Status:** Accepted. Built.

## Context

`aliases.json` has two kinds of entry. `aliases` works both ways and is meant for two spellings of
one thing. `one_way` is for a broader wording: a requirement for the key is met by the values, and
not the reverse.

Some broad entries were in `aliases`. A requirement for "microservices" was therefore met as work
experience by a resume bullet that only said "REST API". "OpenAI" was met by wording about Azure AI.
"MVP" was met by any mention of ASP.NET Web Forms, including work that moved away from it.

Considered and rejected:

- **Make every alias one-way.** On the author's saved postings it also removed true matches that
  rely on two spellings, such as "full stack" and "SDLC".
- **Make the MVP entry one-way.** The requirement is the key, so Web Forms would still meet it.

## Decision

1. These entries move from `aliases` to `one_way`: "distributed software systems", "distributed
   systems", "azure ai / openai integration" and "rest api design and microservices architecture".
2. The "mvp" entry is removed. The pattern is met when the profile names it. This reverses the
   earlier choice to search Web Forms evidence for it.
3. "mvp architectures" is met by "mvp" or "model-view-presenter".
4. "message queue" and "message queues" are met by "rabbitmq" or "service bus". They were met only
   through the two-way "distributed systems" entry.

## Consequences

On 22 saved postings, read against the author's current profile:

- "microservices" drops from work experience to coursework on 3 postings.
- "openai" drops from coursework to no evidence on 1.
- "mvp architectures" rises from no evidence to work experience on 1, and that posting's rating
  goes from Stretch to Worth a try.
- No other rating changes.

Other effects:

- A profile that shows Web Forms but never names MVP now shows MVP as a gap.
- A gap or back-end mark on one of the moved keys no longer spreads to its parts through the alias
  list.
- A drafted resume no longer moves a skill up for a posting that names only a neighbouring one,
  so the order of its skills can change.
- A line that lists several things, such as "microservices, monitoring and logging", is still met
  by any one of them. That is a separate problem and is not changed here.
