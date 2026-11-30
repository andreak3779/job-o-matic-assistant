# 0043 — A project can showcase a skill

**Status:** Accepted. Built. Amended by [0044](0044-back-end-asks-in-sentences-and-quotes.md).

## Context

Portfolio evidence cites the first project in the profile that names the skill. That can be a
project where the skill is a side detail, such as one script, while another project is built in
it. A cover letter then cites the weaker example.

Ranking projects by where the skill sits in their stack was tried against saved postings. It moved
several other citations to weaker projects.

## Decision

1. A project may list the skills it is the example for:

   ```yaml
   - name: Example Toolkit
     showcases: [Python]
   ```

2. For those skills, aliases included, it is cited ahead of other projects that name them. Other
   projects keep profile order.
3. The cover letter lists matching projects in the same order.
4. A showcase is never evidence: the project must name the skill in its name, stack, description
   or skills evidence.
5. The owner decides. Nothing infers it from a project's stack, as in
   [0039](0039-overview-only-skills-are-not-evidence.md).
6. A skill marked `production_use: rudimentary`
   ([0042](0042-rudimentary-production-use.md)) does not choose a work highlight in the cover
   letter. A bullet chosen for another skill is quoted as written, even if it also names it.

## Consequences

- Ratings and statuses do not change; only which work and which project a letter shows.
- In a cover letter, a project showcasing any required skill is listed ahead of the other matching
  projects.
- The resume's Selected Projects section is chosen as before
  ([0036](0036-resume-selected-projects-section.md)).
- A vault using the new field cannot be loaded by an earlier version of the tool.
