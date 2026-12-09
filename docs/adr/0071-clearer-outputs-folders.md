# 0071 — Output folders are named for what they hold

**Status:** Accepted. Amends [0015](0015-single-outputs-hierarchy.md) and
[0068](0068-general-it-resume.md).

## Context

A general resume could be in `templates/`, `it_resume/` or `backend_integration_resume/`, and
`templates/` held the developer resume, the part-time resume and both letters under names such as
`resume.docx` and `general-resume.docx` that did not say which was which. `part-time/` and
`outreach/` said little about what was inside. Leftovers from the first migration still sat in
`outputs/`.

## Decision

1. The folders under the vault's `outputs/` are:

   | Folder | Holds |
   |---|---|
   | `applications` | one folder per developer posting (unchanged) |
   | `part_time_applications` | one folder per part-time posting (was `part-time`) |
   | `it_resumes/general` | the general IT resume (was `it_resume`) |
   | `it_resumes/dotnet` | the .NET developer resume and its letter (was `templates`) |
   | `it_resumes/backend` | the backend integration resume (was `backend_integration_resume`) |
   | `part_time_resume` | the general part-time resume and its letter (was in `templates`) |
   | `cold_outreach_letters` | cold letters with no posting (was `outreach`) |
   | `profiles`, `research`, `learning-plans` | unchanged |

2. `templates/` no longer exists. `generate-profile-resume` writes `it_resumes/dotnet/resume.docx`
   and `generate-cover-letter` without a posting writes `it_resumes/dotnet/cover-letter.docx`. The
   subfolder names the document, so no file is renamed. The resume freshness check reads the
   same folder.
3. `paths.output_dir` stays the only place that builds these paths. Its kinds `it-resume`,
   `it-resume-dotnet`, `it-resume-backend` and `part-time-resume` replace `templates`.
4. A test fails when a folder the code can return is missing from the table above.
5. The vault moves its files with `git mv`, so history follows them. `portfolio/readme-blocks.md`
   goes to `profiles/github/`, and the first migration's leftovers go to the vault's `archive/`.

## Consequences

- A document written before this change is found by its new folder. Nothing in the applications
  log points at these folders, so the log is untouched.
- Old paths in earlier ADRs stay as written; this ADR is the current layout.
- The code and the vault must change together. The vault moves first, then the code, with no
  generating in between.
