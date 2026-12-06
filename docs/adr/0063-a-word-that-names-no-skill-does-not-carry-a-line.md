# 0063 — A word that names no skill does not carry a line

**Status:** Accepted. Built. Related to [0044](0044-back-end-asks-in-sentences-and-quotes.md).

## Context

"Backend experience with Kubernetes cluster administration" rated as a production match at the
author's employer, which lifted the posting from Stretch to Good. The profile has no Kubernetes
work in production.

A sentence-style requirement (six words or more) is split into phrases at "experience with", "and",
"or", commas and similar, and the line is met by its best phrase. That is deliberate: "C#/.NET, or a
comparable language such as Java" is met by any one of its alternatives. Here the split gave
"backend" and "kubernetes cluster administration". "Backend" alone matches any back-end work, so the
line was met without Kubernetes. The same happened with a bare verb that frames a skill:
"building and integrating REST APIs" was met by "building" alone, and "designing and developing
RESTful APIs" by "designing".

This is separate from [0062](0062-how-much-and-which-side-are-lead-in-words.md), which reduces the
lead-in of a short line that shows no evidence. This path rates the sentence before any reduction.

Considered and rejected:

- **Drop "building", "designing" and the like only as stand-alone phrases.** The other phrase
  ("integrating rest apis") then matches nothing as a whole, so a posting that asks for REST APIs,
  which the profile has, fell from Stretch to Pass. That swaps an overclaim for an underclaim.
- **Add "database" and "cloud" to the same list.** "Cloud or on-prem hosting" offers cloud as an
  alternative, so a bare "cloud" can be a real answer. Not approved; a word is added when a real
  posting shows it.
- **Rate the sentence by all of its phrases.** It breaks the alternatives case above.

## Decision

1. `skill_vocabulary.json` gains `bare_prose_words`: backend, back-end, back end, frontend,
   front-end, front end. When one of them is a whole phrase of a sentence-style requirement and the
   sentence has another phrase, it is left out of the rating. When it is the only phrase, it is
   kept. A phrase that only contains one ("backend programming") is a phrase of its own.
2. The verbs that frame a skill (building, designing, developing, implementing, integrating,
   creating, maintaining) join the parser's filler words for sentence lines, so "integrating REST
   APIs" is rated as REST APIs and a bare verb is dropped.
3. The row keeps the posting's wording and shows the phrase that carried the match, as before.
4. The loader rejects a list that is not strings, so a bad entry fails at start-up.

## Consequences

"Backend experience with Kubernetes cluster administration" is no longer met by back-end work; the
row shows the Kubernetes evidence the profile has (coursework). On the 29 job descriptions in the
author's `pass_or_stretch_jobs` folder, read against the current profile, two rows change and no
rating moves. "Experience building and integrating REST APIs" goes from coursework, carried by
"building", to production REST API work; "experience designing and developing RESTful APIs" goes
from production, carried by "designing", to production REST API work. The author's 22 saved
postings were not separable from the folder, so the comparison ran on all 29.

A posting that really asks for back-end work in a sentence with another skill is now rated by the
other skill alone. The back-end ask itself is unchanged ([0041](0041-back-end-only-skills.md)). A
word is added to the list by the author, as in 0062.
