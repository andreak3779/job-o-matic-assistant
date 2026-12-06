# 0058 — Names the author confirmed as the same skill

**Status:** Accepted. Built. Amends [0053](0053-shared-skill-links.md).

## Context

Checking the fit rating against the author's answer key (the accuracy plan, step 6) found names
that the author says are the same skill but that rated differently:

- `sdlc` showed production work, because a fit-only entry let release management meet it, but
  "software development lifecycle" showed only old history and "full software development
  lifecycle" showed nothing.
- "AI-assisted coding" and "MCP servers" showed no evidence, while "AI-assisted development" and
  "MCP server" showed portfolio work.
- "Production debugging" showed no evidence, though the author debugged production problems while on
  call.

The fit-only entry for SDLC sat in `skill_vocabulary.json`, where it applied to one spelling.

Considered and rejected:

- **Copy the SDLC entry to each spelling.** The spellings drift apart again.
- **Strip "full", "production" and similar words from any requirement.** It would also meet
  requirements the author has not confirmed.
- **Treat "Office 365" as "Microsoft 365".** The author did not confirm it, so it stays unmet.

## Decision

All in `skill_links.json`, which the author decides (0053):

1. **Same name:** `sdlc`, "software development lifecycle", "software development life cycle" and
   "full software development lifecycle"; "ai-assisted development" and "ai-assisted coding";
   "mcp server" and "mcp servers".
2. **Shows, one way:** release management shows SDLC (moved from `skill_vocabulary.json`, so every
   spelling gets it), and production support shows production debugging.
3. Not reversed: SDLC does not show release management, production debugging does not show production
   support, and "debugging" alone is not production debugging.

## Consequences

On 22 saved postings, five rows change and one posting's rating changes (Stretch to Worth a try).
All five rows were checked against the author's answers: "full software development lifecycle" and
"software development lifecycle" now show production, "MCP servers" and "AI-assisted coding" show
portfolio work, and "production debugging" shows production. No other row, and no other rating,
changes.

SDLC remains met by release management, as before, now under every spelling. Search reads the same
list, so a query for "production debugging" now also finds production-support bullets.
