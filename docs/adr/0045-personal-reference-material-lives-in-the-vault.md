# 0045 — Personal reference material lives in the vault

**Status:** Accepted. Built (pull requests #94 and #95, merged before this record was written).

## Context

[0013](0013-code-and-vault-split-into-two-repos.md) put personal data in a private vault and code
in the public repo. Some files under `reference/` did not fit that split cleanly. They were not
profile facts, so they stayed with the code, but they described one person:

- The keyword strategy held target titles, search setup, skill gaps and the companies whose
  postings showed them. Scrubbing it for the public repo left placeholders that made it less
  useful to its owner: local search links could not be written, and evidence read as a made-up
  employer.
- The interview preparation notes mixed generic topics with the candidate's own talking points.
  They went stale beside the maintained guide in the vault.
- Two skills typed certification status by hand, and one still planned around an exam that the
  profile showed as on hold.

## Decision

1. Material that records the candidate's own targets, gaps, talking points or search setup lives
   in the vault. The test is whether another user of the code would have to rewrite it.
2. Where a skill or a reader needs the shape, the repo keeps a generic version: `reference/` holds
   a template with placeholders, and `demo-vault/` holds a fictional example.
3. The keyword strategy is `profile/JobSearch_KeywordStrategy.md` in the vault. A skill that reads
   it works without it, from `profile show`.
4. `reference/interview-prep.md` keeps generic topics only. Personal talking points come from the
   vault's `outputs/interview/interview-prep.md` when there is one, otherwise from the profile.
5. Skills read certification status from the profile's Cert Registry. They do not type it.
6. Profile copy that the presence generators read from their `SKILL.md` files stays in the repo.
   Most of it is written to be published, and moving it would change how the generators load it.

## Consequences

- A new user fills in the keyword strategy themselves. `job-fit-advisor` gives role tiers without
  it.
- Earlier versions of the moved text remain in the public git history. History is not rewritten.
- Nothing enforces rule 1. The private-values check catches listed values, not strategy or gaps
  written in ordinary words, so a new personal file has to be noticed in review.
- Point 6 leaves some personal text in the repo. Moving it needs its own decision.
