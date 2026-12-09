# 0069 — Four wordings one posting showed being misread

**Status:** Accepted. Built. Extends [0063](0063-a-word-that-names-no-skill-does-not-carry-a-line.md)
and [0053](0053-shared-skill-links.md).

## Context

One senior .NET and Azure posting was read wrongly in four places:

- "Blazor (Server or WebAssembly) application development" was a production match. The line is split
  into phrases and met by its best one, and "server" alone matched server work that has nothing to
  do with Blazor.
- "Experience using AI-assisted development tools" was a gap, although "AI-assisted development" is
  in the projects.
- "API gateway" was a gap, although the profile lists Azure API Management from courses and labs.
- "asynchronous programming" was not a row at all. It was not in the vocabulary, and nothing linked
  it to async/await.

## Decision

1. `server` joins `bare_prose_words`: it is left out of a sentence-style requirement that has
   another phrase, and kept when it is the only one.
2. "AI-assisted development tools", "AI-assisted software development (tools)" and "AI-assisted
   coding tools" are the same skill as "AI-assisted development" in `skill_links.json`. They are not
   rated as the umbrella AI, which a retrieval or agent project would also meet.
3. API Management shows an API gateway, one way only.
4. "asynchronous programming" and "async programming" join the vocabulary, and async/await shows
   them, one way only.

## Consequences

On the 381 job description files in the author's search folder, no rating moves. The changed rows
are "asynchronous programming", which now appears, and "API gateway", which is now met by coursework.

A posting that asks for an API gateway from another vendor in those bare words is also met by the
API Management coursework. A line that names the vendor ("AWS API Gateway") is not.

A line that really asks for server work in a sentence with another skill is now rated by the other
skill alone.
