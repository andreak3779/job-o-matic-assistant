# 0048 — A result that holds none of the searched words needs a higher score

**Status:** Accepted. Built. Amends [0012](0012-evidence-retrieval-advisory.md) and
[0019](0019-retrieval-module-and-sqlite-index.md).

## Context

A result is kept when it scores 0.60 or more. Much of what sits just above that line is unrelated:
a search for one language returned bullets that only mention a similarly named one, and of 14
labelled queries that should return nothing, 8 returned something.

Measured against 38 labelled skill terms and 14 that should return nothing, then against 40 and 25
further terms fixed before any rule was tried. The further terms are labelled by word match only
and have not been checked by hand.

Considered and rejected:

- **Raise the cutoff for every result to 0.65.** It empties all 14 and 22 of the 25, but recall@3
  on the long-phrase queries falls from 21/24 to 19/24, under its floor.
- **Require a searched word.** It removes what meaning-based search is for: evidence worded
  differently from the question.

## Decision

1. A result that holds none of the searched words is kept only if it scores at least 0.08 above
   the cutoff: 0.68 by default.
2. Any one of the searched words is enough for the ordinary cutoff.
3. The bar follows the cutoff, so `--min-score` moves both and no cutoff still means no cutoff.
4. Keyword-only search is unchanged.
5. "APIs" folds to "api". It did not, so evidence that said "APIs" did not hold the word "api".
6. A narrower name holds the broader ones: Linux, then Debian, then Ubuntu, then Zorin OS. Text
   that says "Ubuntu" holds the word "linux"; text that says only "Linux" does not hold "ubuntu".
7. The rule is part of `retrieval/scoring.py`. That module was the author's to write; the additions
   here were written by Claude Code at the author's request, and its note says so.

## Consequences

| Measure | Before | After |
| --- | --- | --- |
| Should be empty, left empty (labelled) | 6/14 | 12/14 |
| Should be empty, left empty (further) | 17/25 | 23/25 |
| Returned items that are relevant (labelled) | 148/181 | 148/163 |
| Work or portfolio shown (labelled) | 37/38 | 37/38 |
| Work shown (labelled) | 35/36 | 35/36 |
| Recall@3, long phrases | 21/24 | 21/24 |

- Real evidence worded differently can be lost. Without decision 6, a search for "linux" lost both
  work bullets about administering Ubuntu. Other such pairs will need adding as they are found.
- The fit rating already counts Ubuntu for a Linux requirement, from its own list. Retrieval may
  not use the fit module, so the chain is written in both places. The fit list does not name
  Debian or Zorin OS and is not changed here.
- A name inside a longer one does not count as the word: `.net` is not found in `ASP.NET`. Counting
  it was tried and left more work and portfolio items never shown, so it is not done. On the demo
  vault one relevant bullet is lost this way, and the floor for relevant items shown goes from 37
  to 36, while the floor for their share rises from 0.82 to 0.94.
- "Relevant" means the item mentions the term, which favours a rule about words. The long-phrase
  recall is the check that does not.
- The value 0.68 was chosen on these queries, including the known wrong matches.
- The fit rating does not use retrieval and does not change.
- A term of several words still matches on any one of them, so a long product name can bring up
  items that share only a common word.
