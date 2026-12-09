---
name: general-it-resume
description: >
  Creates or updates the candidate's general IT resume for job-site uploads: a broader
  framing than the Full-Stack .NET one (software development, databases, systems,
  business applications, cloud, support). No job description required. Use whenever the
  user says "general IT resume", "IT resume", "update my IT resume", "create an IT
  resume", or wants one resume for IT support, systems, database or mixed IT roles.
  For the .NET developer job-board resume use fullstack-net-profile-resume; for a
  resume tailored to a posting use
  create-a-cover-letter-and-tailored-resume-for-job-description. Output: one DOCX,
  generated from the current profile, replacing the last one.
---

# General IT Resume

One resume, kept current, for IT roles wider than .NET development.

```bash
python -m jobomatic generate-it-resume --check-pages
```

It builds the resume from the profile as it is now and replaces
`outputs/it_resumes/general/<Firstname>_<Lastname>_IT_Resume.docx` in the vault, with a PDF beside it. (`--no-pdf` skips the PDF,
`--out` writes somewhere else. The MCP tool is `generate_it_resume`.)

There is exactly one DOCX and one PDF: no dated copies. Never edit them by hand, because the next
run replaces both.

## Where the wording comes from

Employers, dates, certifications, project links and contact details come from the profile. The
wording chosen for this resume is in these optional fields of the vault's `profile/` YAML:

| Field | In | What it is |
|---|---|---|
| `it_headline`, `it_summary` | `identity.yaml` | Tagline and the two summary sentences |
| `it_lines` | `skills.yaml` | The skills section, one `label` and `skills` string per line |
| `it_bullets` | a role in `roles.yaml` | That role's bullets, printed as written |
| `it_bullets`, `it_subtitle` | a project in `projects.yaml` | Puts the project on the resume (at most 4) |
| `it_resume: false` | an entry in `education.yaml` | Leaves it off |

An empty field falls back to the platform resume's content. In `it_summary` and `it_bullets`,
`{pluralsight_courses}`, `{pluralsight_labs}` and `{learn_modules}` are filled from the imported
learning data, so never type those numbers.

## Steps

1. **Check the wording against the profile.** The `it_` fields are written by hand, so they can
   fall behind the rest of the profile. Run `git log -p -- profile/` in the vault since the DOCX
   was last committed, then compare each `it_` line with it: removed or softened claims first,
   then test counts, level labels (portfolio, coursework) and new facts worth adding. Edit the
   YAML, following `reference/writing-style.md`, and run `python -m jobomatic profile validate`.
2. **Generate**, with the command above. It fails if the resume is over 2 pages.
3. **Look at every page.** Convert to PDF in a scratch folder with absolute paths:

   ```bash
   soffice --headless --convert-to pdf --outdir <scratch> <file>
   pdftoppm -png -r 70 <scratch>/<name>.pdf <scratch>/page
   ```

4. **Report** what changed, what you removed and why, the page count and the file path. Offer
   strong facts you left out; let the user choose. Ask before committing or pushing anything in
   the vault.

## Content rules

- Tagline: an IT identity with up to three areas, not a single stack.
- Summary: two sentences, the strongest measured result among them.
- Skills: group by kind of work (software development, databases and reporting, systems and
  scripting, business applications, cloud and DevOps, support and delivery, testing and AI
  tools). Lead each line with what has been used at work.
- Experience: favour the bullets that matter across IT (production and end-user support,
  database and server administration, scripting, releases, integrations) over developer detail.
- Never add a skill or claim that is not elsewhere in the profile.
