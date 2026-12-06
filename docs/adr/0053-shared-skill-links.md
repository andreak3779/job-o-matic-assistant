# 0053 — One list of how skill names relate, read by the rating and by search

**Status:** Accepted. Built. Amends [0009](0009-skill-terms-from-sentence-bullets.md),
[0048](0048-higher-bar-without-a-searched-word.md) and [0049](0049-neighbouring-skills-are-not-the-same-skill.md).

## Context

The fit rating's aliases mostly work both ways, so a broad wording met a narrow requirement: T-SQL
met "SQL Server", ".NET" met "C#", "testing" met "integration testing" and "Azure DevOps" met
"Azure". Other true relationships were missing, such as EF Core being an ORM. Evidence search
held its own short copy of one chain.

Considered and rejected:

- **Make every alias one way.** It changes ratings widely and loses true matches.
- **Let the search module read the fit module.** Their separation is a module boundary.
- **Let search count a broader name for any query that shares a word with it.** SQLite work then
  ranked for "SQL Server".

## Decision

1. `jobomatic/skill_links.json` is the shared list, read through `jobomatic.skill_links`, which
   belongs to neither module. It holds four kinds of entry: names for the same thing; what a name
   shows, one way and following on; wordings that never meet a requirement; and longer names that
   do not count as a shorter one inside them.
2. The author decided each relationship. Among them: SQL Server and Sybase show T-SQL, and Sybase
   never shows SQL Server; "Azure DevOps" is not Azure; ".NET" does not show C#, as it may be
   VB.NET; .NET 5 and later show .NET Core, .NET Framework does not; web application security and
   API security do not show each other; test frameworks show unit testing and testing; gRPC and
   GraphQL show API design, Protocol Buffers alone does not.
3. The older alias file stays for posting phrases. The never entries apply over it.
4. Search holds a name's other and broader names only when the query asks for that name.

## Consequences

On 22 saved postings, read against the author's current profile, no rating or row changes. Asked
on their own, ten skill names rate higher, from no evidence, coursework, portfolio or old history.

In the author's labelled search queries, long-phrase recall is unchanged. On short terms, 146 of
165 returned items are labelled relevant (147 of 163 before) and work evidence is shown for 34 of
36 queries (35 before). Each changed result was read: the added items are evidence through a
listed relationship that the labels do not know, such as SQLite for "sql".

Other effects:

- A bullet that says only "Azure DevOps" no longer counts as Azure when documents order bullets.
- On the demo profile the sample posting goes from Strong to Worth a try.
- Search still returns "Sybase SQL Server" text for a "SQL Server" query: it matches words.
- "ASP.NET Core" alone still meets "ASP.NET Core Web API".
