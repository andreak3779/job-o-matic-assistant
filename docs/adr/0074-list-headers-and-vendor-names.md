# 0074 — A list header is not a skill, and what a posting names must reach the rating

**Status:** Accepted. Built. Related to [0021](0021-fit-rating-weights-core-requirements.md),
[0052](0052-list-rows-claim-evidenced-names.md) and
[0063](0063-a-word-that-names-no-skill-does-not-carry-a-line.md).

## Context

One real posting rated Pass although it asked mainly for the .NET stack the profile holds in
production. Three things in its requirements list caused it:

- "Experience with the following technologies:" is a header for the lines under it. It was read as
  a requirement, rated as a core gap, and used up one of the five positional core slots.
- "Microsoft .NET/.NET Framework in C#." was split at the slash into "Microsoft .NET" and ".NET
  Framework in C#". Neither piece reduced to a known skill, so both were searched for as whole
  phrases, found nothing, and rated as core gaps. C# never became a row.
- The web table showed an either/or line met by one name ("AWS, GCP, or Azure", met by Azure) with a
  red "No evidence" row for each other name, as if the line had three gaps.
- "Testing tools such as Selenium, Playwright, or WireMock" became one choice, "testing / Selenium /
  Playwright". "Testing" is a category word, so any unit-test work met the line and it showed
  production evidence, although the line names three test-automation tools.

A deeper read of the same posting found what the tool never saw:

- A nine-line "What Makes You a Great Fit" list was read by nothing. A sentence above it says "you
  don't need to check every box", so it is optional.
- MSMQ, ElasticMQ, WireMock, Insomnia, Bruno, HL7 and FHIR were "names to check" and never scored.
  The whole line naming HL7 and FHIR was "not scored", so that gap never touched the rating.
- "Jenkins or similar CI servers" and "similar API tools" produced rows for "CI" and "API", met by
  any related work and counted as core, and Jenkins was required although the line accepts similar.
- Skills named only in the duties (TypeScript, Agile, code reviews) were not shown anywhere, and a
  duties heading such as "What You'll Spend Your Time Doing" did not close a list above it.

Considered and rejected:

- **Add "Microsoft .NET" to `aliases.json`.** It fixes one name. The same shape appears for
  "Microsoft Azure" or "Microsoft SQL Server", and the alias list grows with every posting.
- **Treat every line that ends in a colon as a header.** "Proficiency in C#:" names a skill and
  must still be scored.
- **Keep "testing" a category word.** A category joins the examples after it into one choice, and
  a word that any test work matches then meets the line on its own. "AI" had the same problem and is
  already an umbrella ([0022](0022-umbrella-skills-scored-by-their-parts.md)).
- **Hide the unmatched names of an either/or line.** The reader should still see which names were
  listed and which one met the line.

## Decision

1. A required or nice-to-have line that ends in a colon, names no known skill and reads as a list
   header is not a row, does not count as a required line, and does not take a core slot. It reads
   as a header when it says "following" ("Experience with the following technologies:"), ends in
   "such as:", "including:" or "include(s):", or is a bare "Experience with:" (also proficiency,
   knowledge, familiarity or expertise; with, in, of or using). Any other colon line may hold a
   requirement the vocabulary lacks ("Experience with Frobnicator:", "Experience with the tools
   listed below:"), so it is not dropped: it stays a row, or shows under "Required lines not scored"
   or the soft requirements. A header worded "these" or "below" therefore shows as a row too.
2. `reduce_vendor_name` (in `terms.py`) treats "Microsoft" or "MS" directly before a known name as
   framing, so "Microsoft .NET" is read as `.NET`. The parser tries it only when `reduce_to_terms`
   finds nothing in a piece, so `reduce_to_terms` itself is unchanged.
3. A piece that is only "<term> in <term>" (".NET Framework in C#") is two rows, one for each term,
   as a list joined by "and" already is. The second term must be a programming language (C#, Java,
   Python, JavaScript, TypeScript and so on) and the first must not be a language, tool, platform
   or data store: "Docker in Azure", "Kubernetes in Java" and "SQL in Python" only say where the
   first runs or is used, and "Python in Java" names two languages, so each stays whole. Anything
   else with two terms stays whole.
4. In the web fit table, when an either/or line is met, each listed name with no evidence is shown
   as "Alternative: not needed" and not as "No evidence". When no name has evidence, every name
   stays a gap. The command-line and MCP text already read "work: azure; none: aws, gcp" and is
   unchanged.

5. "testing" moves from `category_terms` to `umbrella_terms` in `skill_vocabulary.json`. Written
   with examples after it, the examples carry the requirement ("Selenium / Playwright"). Written
   alone ("strong testing experience") it is scored as before.

6. `skill_vocabulary.json` gains MSMQ and ElasticMQ (message broker group), WireMock, Insomnia and
   Bruno (the last two `list_only`, as ordinary words), HL7 and FHIR. A new `api client` group
   (Postman, Insomnia, Bruno) and the phrases "CI servers", "build servers" and "API tools" in
   `or_other` make "or similar" widen the named tool to its group, as it already does for "cloud
   platforms". "integration test suite" expands to integration testing and "distributed
   architecture" to distributed systems.
7. A line that ends in a colon and says "you don't need to check every box" (or "do not"; check or
   tick; every, all or each; box or boxes) opens a nice-to-have list, whatever the heading above it
   is called, provided the line goes on to say what is wanted ("but ...", "if you have:"). Other
   wording does not: "you don't need to have all of these, but we expect the following:" still
   introduces required skills, and so does a box line that also says "require", "must" or
   "expect", or that stops at "to apply:", where the hard requirements follow. A bare "What makes
   you a great fit" heading is not enough either: postings also use it for the main list. A header
   line that carries a years figure ("5+ years of experience with the following:") is dropped as a
   header but its years minimum is still listed.
8. `ParsedJD.duty_skills` and `FitResult.duty_skills` hold the skills named under a duties heading
   that no required or nice-to-have line names. They are listed ("Also named in the duties"), never
   scored. A broad kind word such as "testing" is left out. The list appears in the fit-check text,
   the web page and the gap-analysis report. A duty bullet wrapped onto a lower-case line stays one
   bullet; a short unmarked line ending in "?" or "!" ("Why join us?") or an indented heading that
   follows a blank line and names no skill ("  Benefits") ends the duties list. Inside a duties
   list a plain line of more than six words that is not a duties heading and does not end in a
   colon is prose between bullets, and the list goes on.
9. "What you'll spend your time doing" and similar duties headings close a list above them.

## Consequences

The posting above moves from Pass to Stretch; the remaining core gap is a real one. A header that
names a skill is still scored. The testing line above is now met only as far as the profile shows
Selenium or Playwright, which is coursework at most. "Testing in Python" now gives two rows, testing and Python, which is
what the posting asks for. A nice-to-have sentence that names no skill still shows as a row, as before; nice-to-have rows do
not count toward the rating. The rating of an either/or line is unchanged: only how the web table
words the names without evidence changed.
