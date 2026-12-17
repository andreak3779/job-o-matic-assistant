# Repo-wide rules

## Protected-characteristic disclosure in application documents

Applies to every project, skill, tool and generator in this repo (resumes, cover letters, cold-outreach letters, job-board text, LinkedIn/GitHub text, thank-you letters, interview prep).

- Never add any protected-characteristic or self-identification information (any characteristic protected under human-rights law) to a generated document by default, and never infer it from other files.
- Exception: if a job description asks applicants to self-identify (required, preferred, or an invitation to self-ID), ask the user whether to include it for that specific posting. Add it only after an explicit yes for that posting. If the answer is no or unclear, leave it out.
- Confirmation is per posting. A past yes does not carry over.
- Do not write the user's personal characteristics into repo files. Keep this rule generic; the user's details stay in private memory, not in committed files.

## No made-up facts

Applies to the profile and to every document or draft built from it.

- Never invent, infer or embellish a fact: an employer, client, title, date, skill, tool, version, number, result, certificate or availability. If it is not in the profile or stated by the user, leave it out or ask.
- Name an employer or project for a skill only when that entry's own text says so. A fit table, a generator draft or a match on a similar name is not proof: read the entry first.
- Keep production, portfolio, course and lab experience distinct, and do not imply a newer version or more recent use than the profile shows (a "version 17 or later" requirement is not met by older work).
- Add to the profile only what the user stated or a source file shows, in their terms. Do not fill gaps or round up.
- When the user corrects a fact, fix its source, then say where else the wrong claim appears. Documents already sent are not rewritten.

## When a branch needs an ADR

Add one under `docs/adr/`, in the same PR as the change, when the branch:

- changes how a fit rating or gate behaves
- changes where data lives, what is public, or what a privacy check covers
- adds, removes or replaces a dependency, interface, command or tool
- changes a module boundary or a stored data format
- reverses or amends an earlier ADR

Bug fixes that restore documented behaviour, docs corrections, tests, refactors with no behaviour change and dependency version bumps do not need one, unless the work was planned in plan mode (see below). Every PR description says either `ADR: NNNN` or `No ADR: <reason>`. If unsure, ask before opening the PR.

## Implementation plans (plan mode)

Every implementation plan made in plan mode follows these steps, in order:

1. **ADR.** Include a draft ADR in the plan (number, title, context, decision, consequences), whether or not the list above would require one. Write it to `docs/adr/` as the first step once the plan is approved.
2. **Senior Developer review.** Review the plan yourself once in that role, and revise the plan with the changes.
3. **Software Architect review.** Then review the revised plan once in that role, and revise it again. Use a separate agent for this review only when the change touches fit ratings or gates, stored data, what is public, or module boundaries: a mistake there costs the most. Start a fresh read-only agent (the `Plan` type, not a fork), and give it the plan file's path and what the user has already decided. For other changes, reviewing it yourself is enough.
4. **Show the review changes.** The plan has a section for each review listing what it changed, or saying that it changed nothing.
5. **Approval.** Present the final plan to the user for approval. Do not change anything outside the plan file until they approve it.

# Skills, reference and templates

`skills/` holds one folder per workflow (`SKILL.md`), `reference/` the material their steps load, and `templates/` layout notes and examples. `skills/README.md` lists them. `.claude/skills/<name>` are symlinks to `skills/<name>`. Personal data is never here; it lives in the vault.

## Career facts come from the profile

- Skills read the profile with `python -m jobomatic profile show full|facts|section "<name>"|contact` (add `--public` for the public view). Generators load it through `jobomatic.bootstrap.load_profile()` or `load_presence_view()`. Never read raw source files or an old export directly.
- The profile is typed YAML in the vault's `profile/` folder. There is nothing to build: edit the YAML, then run `python -m jobomatic profile validate` (it also warns when counts written in the profile text no longer match the imported learning data). If the profile looks wrong, fix the YAML in the vault; do not patch around it in a skill.
- `profile show full` is about 11,500 tokens. Use it only when the skill needs the resume and career prose (cover letter, resume, interview prep). For facts, a section or contact details, use `facts`, `section "<heading>"` or `contact`. The profile has two headings named `## Key Differentiators`; `section` matches the first.
- Completed Pluralsight and Microsoft Learn items are in the vault's `profile/learning/items.yaml`, written only by `python -m jobomatic learning import` (ADR 0017). Counts and hours are computed (`learning stats`), never typed. `learning lookup` and `list` exist so a skill never loads the whole file. Pluralsight and Learn overlap on GitHub Copilot and C#; Learn's Azure coverage is conceptual and the hands-on Azure labs are Pluralsight, so do not double-count.

## Fit ratings and gates

- The rating is computed in code (`src/jobomatic/fit/`). Skills read it from `fit-check` or `gap-analysis` output and never re-derive it. Call `rate_parsed_jd(parsed, profile)`, not a hand-built `rate_fit(...)`, so the location rules and the unscored-lines list are never forgotten.
- A location Pass (Quebec, hybrid or on-site outside the home city, Atlantic-only remote, French required) is a Pass whatever the skills say. Pass it through as "skills aren't the blocker" and do not recommend a learning plan (ADR 0008).
- Sentence-style JD bullets are reduced to skill terms by `src/jobomatic/fit/skill_vocabulary.json` (ADR 0009). Add a term there when a real posting names a technology that shows up under "Required lines not scored".
- The gate (`jobomatic.gate`, ADR 0003) decides when documents may be generated; its overrides (`--confirm-gaps`, `--confirm-reapply`, `--confirm-below-minimum`) are used only when the user says so. A Strong or Good rating that carries a low-confidence notice (the posting was read thinly) is held by the same `--confirm-gaps` until the user says yes (ADR 0037).

## Hardcoded facts in skills

Cert status, course counts and similar numbers go stale when written as prose. Audits in August 2026 found them back in the skills twice. Use `{fragment_name}` placeholders filled from `jobomatic.profile.copy_fragments.compute_copy_fragments()` (`course_count_sentence`, `cert_status_short`, `azure_course_lab_sentence`, `github_copilot_course_count`, `leadership_course_count`) or tell the skill to derive the number at generation time. Run `python scripts/check_skill_hardcoding.py` after editing any `SKILL.md`; it is a heuristic scanner, so read each finding.

## Generated documents

- Output goes to the vault's `outputs/` (ADR 0015). `*.docx` and `*.pdf` are never committed to this repo (the pre-commit hook refuses them); the private vault does track them, because they are the record of what was sent. Generate with `python-docx`; there is no Node.js dependency. Check a generated `.docx` visually before delivering it.
- Page counts: the quick way is `--check-pages` on `generate-resume`, `generate-cover-letter`, `generate-profile-resume` or `render` (ADR 0024). It finds LibreOffice itself, trying `soffice` on the PATH and then the Flatpak; set `JOBOMATIC_LIBREOFFICE=flatpak` only to force the Flatpak. On this machine both work: the system `libreoffice-writer` and the Flatpak (`org.libreoffice.LibreOffice`). A distro `libreoffice-common` alone installs a `soffice` that cannot open a DOCX; it needs `libreoffice-writer`. To measure by hand, convert with absolute paths: `soffice --headless --convert-to pdf --outdir $S $O/resume.docx` (or through the Flatpak: `flatpak run --filesystem=$O --filesystem=$S org.libreoffice.LibreOffice --headless --convert-to pdf --outdir $S $O/resume.docx`), then `pdfinfo $S/resume.pdf | grep Pages`. A resume is at most 2 pages and a cover letter exactly 1. Write the PDFs to a scratch folder, not `outputs/`.
- The one deliberate write to hand-maintained interview material is `interview_prep --update-star-bank`, which updates `last_used` and `used_for` in the vault's `profile/stories.yaml` and nothing else.
- Learning-plan PDFs are rendered from a role config by `python -m jobomatic generate-learning-plan <config>`. Copy `templates/roles/_example.json`, keep real configs in the vault's `profile/roles/`, and reuse the same output filename so git history is the version history. Allowed colours: `NAVY`, `RED`, `AMBER`, `GREEN`, `PURP`, `BLUE`, `LGRAY`, `MGRAY`, `WHITE`.

## Presence skills (LinkedIn, GitHub, Jobgether, Indeed/ZipRecruiter, Pluralsight)

- They read the public view of the profile (`profile show --public`, or `load_presence_view()`); only fields marked public can reach them (ADR 0018). Draft copy uses Copy Fragments placeholders, not literal numbers.
- Each skill has a matching generator in `src/jobomatic/presence/` (command `generate-linkedin`, `generate-github`, `generate-jobgether`, `generate-job-board`, `generate-pluralsight`; also MCP tools) that reads the skill's own `SKILL.md` templates, so the conversation and the command cannot drift apart. Each writes its own draft file under the vault's `outputs/profiles/<platform>/`; keep one file per skill.
- Every presence skill has a post-exam checklist ("check cert status, then update this surface"); follow that shape for a new one. Indeed, ZipRecruiter, Jobgether and Pluralsight publish no fixed character limits, so those skills give practical targets and say so.
- The keyword strategy is job-search strategy, not presence content. The real one is personal and lives in the vault's `profile/JobSearch_KeywordStrategy.md`; `reference/JobSearch_KeywordStrategy.md` is only the generic template (ADR 0045). The file also holds the role targets and the words to spot for gaps; the profile's gaps list is still the source, and the profile wins when they disagree (ADR 0076).
