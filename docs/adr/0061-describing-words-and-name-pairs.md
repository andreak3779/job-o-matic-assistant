# 0061 — Describing words are not a different skill

**Status:** Accepted. Built. Amends [0009](0009-skill-terms-from-sentence-bullets.md) and
[0060](0060-listed-sentences-are-separate-requirements.md).

## Context

A short requirement line with a skill name and a describing word was rated as one whole phrase, so
it showed no evidence even when the name alone did: "Kubernetes container orchestration" (Kubernetes
is coursework), "Experience with OpenAPI specifications" (OpenAPI is portfolio), "HTTP API design"
(API design is production), "Microsoft Azure App Services" (Azure App Service is coursework),
"Experience writing T-SQL stored procedures" (both names are production). A list headed
"Relational databases: Postgres, SQL, MySQL" was one phrase too, and "SQL" there means SQL Server.
The author's answer key marked each an underclaim.

Considered and rejected:

- **Drop any extra word.** "Kubernetes cluster administration" is not Kubernetes work; "Docker
  containerization" and "Git version control" were not approved and stay as written.
- **Rate "T-SQL stored procedures" by T-SQL alone.** A line that joins two names would pass on one.
- **Read bare "SQL" as SQL Server everywhere.** Outside a list of database products it is the query
  language.

## Decision

1. `skill_vocabulary.json` lists the describing words the author approved: trailing "container
   orchestration" and "specification(s)", leading "HTTP". "Experience with/writing/in ..." framing,
   a leading "Microsoft" before Azure, and a plural "services" are dropped the same way.
2. This applies only when the whole wording shows no evidence. It can lift a gap and never changes
   a wording that already shows evidence.
3. `rated_by_all` lists lines that join two names; the line shows the weaker one ("T-SQL stored
   procedures"). If either name is a gap, the line stays a gap.
4. A `database_headings` heading followed by a plain list of products becomes the heading plus one
   requirement per product, each counted. A bare "SQL" in such a list is rated as SQL Server. The
   heading is met by any of its products (`satisfied_by`).

## Consequences

On 22 saved postings, three single-name rows move from no evidence to the name's level (HTTP API
design: production; Kubernetes container orchestration and Microsoft Azure App Services:
coursework), and one list becomes four rows (heading met, Postgres coursework, SQL Server and MySQL
production). One rating changes: a posting moves from Stretch to Worth a try. A draft resume
for a posting that asks for "relational databases" now ranks its Database & SQL skill group above
Frontend & UI, because that requirement is met; the demo-profile snapshots for `render-draft-resume`
were re-recorded for it, and nothing else in them changed. Adding a word to the
vocabulary lists is a deliberate edit by the author, checked by tests that fail on a bad entry.
