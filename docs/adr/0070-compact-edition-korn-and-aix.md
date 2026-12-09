# 0070 — SQL Server Compact is not T-SQL; a negated name is not evidence; Korn shell and AIX are read

**Status:** Accepted. Built. Extends [0053](0053-shared-skill-links.md).

## Context

- A "T-SQL" requirement was credited to a job where the only SQL Server named was "SQL Server
  Compact Edition". "SQL Server" is evidence of T-SQL, and the search found it inside the longer
  name of a different, embedded database. Generated cover letters then said the candidate had used
  T-SQL and SQL Server at that employer.
- A mandatory line asking for Korn shell scripts in IBM AIX made no row. Neither name was in the
  vocabulary, so the posting was rated without them.

## Decision

1. "SQL Server Compact" is listed under `never_inside` for "sql server" in `skill_links.json`.
2. A name written right after "not", "no", "never" or "without" (with an optional "a", "an", "any"
   or "the") is not evidence of that name. A profile can then say "an embedded database, not SQL
   Server" without the sentence counting as SQL Server. Only a name directly after the negation is
   skipped, so "no production PostgreSQL experience", which records coursework, is unchanged.
3. "Korn shell", "Korn", "ksh", "AIX" and "IBM AIX" join the vocabulary. The Korn spellings,
   including "Korn scripting", are the same skill, as are "AIX" and "IBM AIX".

## Consequences

A profile whose only SQL Server work is the Compact edition now shows a gap for SQL Server and
T-SQL.

Documents generated before this change are not rewritten: they are the record of what was sent.
