# 0047 — Evidence results are grouped by source and carry the profile's limits

**Status:** Accepted. Built. Amends [0019](0019-retrieval-module-and-sqlite-index.md).

## Context

`evidence`, `search` and the `search_evidence` tool showed one ranked list of three. Short course
titles that repeat the searched word score highest, so work and projects rarely appeared. On the
author's record, for 38 short skill terms that had work or project evidence, 19 showed any of it,
and the two largest projects never appeared.

The list also ignored what the profile says about a skill. A skill marked as overview only
([0039](0039-overview-only-skills-are-not-evidence.md)) still showed courses at a high score.

Considered and rejected:

- **Weight work and projects higher in one list.** It needs a weight tuned on a small label set,
  and one source can still crowd out another.
- **Split project descriptions into smaller chunks.** Tried by experiment: sentences and
  400-character blocks changed nothing measured; one piece per skill showed work or portfolio for
  21 of 38 terms and lost some work results.
- **Three results per group.** It showed work or portfolio no more often than two.
- **Raise the score cutoff here too.** The evidence for a new value is too thin; it is left for a
  later decision.

## Decision

1. Results are listed in three groups, in this order: work (resume bullets and interview stories),
   portfolio (projects) and coursework. Each group is ranked on its own and shows up to two.
2. `--k`, and the tool's `k`, count results per group. The default is 2.
3. The cutoff and the scoring are unchanged, and apply within each group.
4. A source that was not searched is named as not searched, never shown as empty.
5. When the searched term names a gap the profile marks `evidence: overview` or
   `production_use: rudimentary`, a note says so above the results. The results are still shown.
6. The note is worked out in the commands layer from the fit engine's own name matching. The
   retrieval module still does not read the profile.
7. A rationale cites items by their number in the list shown. Before, it numbered only the items
   sent to the model, so a citation could point at a different line.

## Consequences

- On the author's record, work or portfolio now shows for 37 of the 38 terms.
- There are up to six results instead of three, and a smaller share of them are relevant (about
  82% against 96%). A group can show a weak match because stronger items are in another group.
- Queries that should return nothing still return what they did.
- `search_evidence` can now say that a skill is overview only or rudimentary. Gap marks are private
  profile data; `fit_check` already returns the same facts to the same client. The note is not
  added to the prompt `--explain` sends to a chat model.
- A skill marked as a back-end-only gap ([0041](0041-back-end-only-skills.md)) gets no note.
- The fit rating does not use retrieval and does not change.
