# 0068 — The general IT resume is built from the profile and replaces the last one

**Status:** Accepted. Built. Amends [0015](0015-single-outputs-hierarchy.md). The one-DOCX rule is amended by [0072](0072-general-resumes-come-as-docx-and-pdf.md): a PDF is written beside it.

## Context

The platform resume (`generate-profile-resume`) is framed for Full-Stack .NET work. A resume for
wider IT roles was written by hand and kept only as a DOCX, so it fell behind the profile.

Considered and rejected:

- **Pick everything from the profile by rule.** A role holds many more bullets than fit, and the
  rules choose and trim them badly.
- **A separate content file for this resume.** A second place to maintain, which falls behind the
  profile in the same way.
- **A skill only, editing the DOCX.** No command line or MCP use.

## Decision

1. `generate-it-resume` and the MCP tool `generate_it_resume` call one command, which builds the
   resume from the current profile, writes
   `outputs/it_resumes/general/<Firstname>_<Lastname>_IT_Resume.docx` (first `outputs/it_resume/`;
   renamed by [0071](0071-clearer-outputs-folders.md)) and overwrites it. That folder is new
   in the output hierarchy. No sidecar is written, so the folder holds one file.
2. The profile gains optional, private fields for this resume's wording: `it_headline`,
   `it_summary`, `it_lines`, `it_bullets` (roles and projects), `it_subtitle` and `it_resume`
   (education), in the way [0057](0057-linkedin-role-bullets.md) did for LinkedIn. An empty field
   falls back to the platform resume's content.
3. Course, lab and module counts can be placeholders, filled from the learning data.
4. Up to four projects, and no word limits. Two pages is checked with `--check-pages`.
5. No posting is involved, so no gate runs and nothing is logged.
6. The `general_it_resume` skill checks the wording against the profile before generating.

## Consequences

- A change made in the DOCX itself is lost at the next run.
- The `it_` wording is written by hand. Nothing in code notices when a claim elsewhere in the
  profile changes.
- A new role or project is on the resume with fallback wording (a role) or not at all (a project,
  once any project has `it_bullets`) until its `it_bullets` are written.
- The MCP tool does not check the page count.
