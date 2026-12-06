# 0051 — Work arrangements are not skills, and "PL/SQL" is one name

**Status:** Accepted. Built. Amends [0009](0009-skill-terms-from-sentence-bullets.md).

## Context

Two readings of a posting were wrong:

- "Remote, distributed team experience" was split at the comma into two required skills, "Remote"
  and "distributed team experience". Both counted as core, and could make a posting a Pass.
- "PL/SQL" was split at the slash into "PL" and "SQL", so SQL work counted toward an Oracle
  requirement. "TCP/IP" and "PL/pgSQL" split the same way.

Considered and rejected:

- **Drop any line that says "remote" or "distributed".** "Distributed systems" and "remote support"
  are skills.
- **Never split on a slash.** "Entity Framework/Dapper" is a choice of two.

## Decision

1. A requirement line made only of work-arrangement words, now including "distributed team",
   "working", "experience" and "in", is not read as a requirement.
2. The slash in "PL/SQL", "PL/pgSQL" and "TCP/IP" does not split, in a posting line or in
   matching. "CI/CD" is unchanged: one name in a posting line, with both halves read in matching.
3. "Oracle PL/SQL" is one skill name, met by "PL/SQL".

## Consequences

On 22 saved postings, read against the author's current profile, one changes: two rows from an
arrangement line are gone, and its rating goes from Pass to Stretch.

Other effects:

- A PL/SQL requirement is no longer met by SQL work.
- A line such as "Experience working in a remote team" no longer appears under the lines that
  could not be scored. The location rules still read the posting's arrangement.
- A short line that names a skill among other words, such as "Experience writing PL/SQL stored
  procedures", is still rated as the whole phrase. That is a separate problem.
