# 0060 — A sentence that lists names asks for each name

**Status:** Accepted. Built. Amends [0009](0009-skill-terms-from-sentence-bullets.md) and
[0052](0052-list-rows-claim-evidenced-names.md).

## Context

A posting line such as "Microservices, application monitoring, logging, and observability" asks for
four things. The parser read the four names, but because the line is six words long it also kept the
whole sentence as one requirement, and the rating used that. A sentence is rated by its best
phrase, so one name with production work (monitoring) made the whole line show production, though
microservices was coursework only and logging and observability showed nothing. The author's answer
key called this an overclaim and asked for four separate claims, each counted on its own.

"Experience with Azure and REST APIs" was already split into one row each (two names joined by
"and"); a list of three or more with a modifier word ("application monitoring") was not.

Considered and rejected:

- **Rate the sentence by its weakest name.** One gap would hide real work with the other names and
  would count once, not once per name.
- **Show each name but count the sentence once.** The author asked for each to count.
- **Allow any words around a name.** "Azure Data Factory" would be reduced to "Azure".

## Decision

1. A requirement line that is a list of three or more short items, each exactly one skill name plus
   filler words ("application", "database"), becomes one requirement per name, counted in the rating
   like any bare comma list.
2. It is not split when it holds a choice or examples ("or", "such as", a slash), a bracket or a
   colon, an item longer than three words, or an item with a word that is not filler.

## Consequences

On 22 saved postings, one line changes: the sentence above goes from one production row to four
(microservices: coursework; monitoring: production; logging and observability: no evidence). No
rating changes. A posting with more such lines would count each name, so a long list of unmet names
now weighs as many gaps as it names.
