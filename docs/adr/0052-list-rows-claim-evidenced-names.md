# 0052 — A list requirement claims only the names with evidence

**Status:** Accepted. Built. Amends [0038](0038-some-of-lists-and-especially-wanted-skills.md) and
[0021](0021-fit-rating-weights-core-requirements.md).

## Context

An either/or list is one requirement met by its best-evidenced name. The row kept every name, so
the table and the documents gave that name's evidence to all of them: "Git / CI/CD / Terraform /
Bicep" showed production experience although Terraform and Bicep were coursework.

Considered and rejected:

- **Split a list into one requirement per name.** A missing alternative would count as a gap,
  which a choice does not ask for.
- **Name only the names from one employer**, as "some of" lists do. Work experience with a name
  from another employer would be left out of the documents.

## Decision

1. For an "A / B" requirement, each name is also rated on its own.
2. The requirement's name keeps only the names with the same kind of evidence the row shows, and
   its evidence names every source of those names.
3. The fit table, gap report and web page show every listed name and which kind of evidence each
   has. Evidence search still searches every name.
4. The row's status and the rating do not change.

## Consequences

On 22 saved postings, no status or rating changes. Documents claim fewer names on list rows.

Not covered:

- A list written as a sentence or in brackets, such as "microservices, application monitoring,
  logging, and observability", is still rated and claimed whole.
- A missing alternative is shown but never counted as a gap.
