# 0050 — Integration work and name variants are matched

**Status:** Accepted. Built.

## Context

The fit rating missed work experience that was worded differently from the posting:

- "API integration" rated as coursework and "third-party integrations" as no evidence, although
  resume bullets said "integrated ... with third-party APIs".
- "REST APIs" rated lower than "REST API".
- "SOA" rated lower than "service-oriented architecture".

Considered and rejected:

- **Match any bullet that says "third-party" and "API".** A prototype that never reached
  production would then count as integration work.
- **Strip every plural.** Only "APIs" is known to cause this, and a general rule would change
  names that end in "s".

## Decision

1. A requirement for "API integration" or "third-party integrations", in singular, plural or
   unhyphenated form, is met by the wording "with third-party API", "with third-party Web API",
   "third-party API integration" or "third-party integration". It works one way only.
2. "SOA", "service-oriented architecture" and "service oriented architecture" are one name.
3. A requirement ending in "APIs" is also read in the singular.

## Consequences

On 22 saved postings, read against the author's current profile:

- "rest apis" rises from coursework to work experience on 1.
- "soa" rises from coursework to work experience on 2.
- "web apis" stays work experience but cites a more recent role.
- No rating changes.

Other effects:

- Integration work worded without "third-party" is still not matched, for example "integrated one
  product with another".
