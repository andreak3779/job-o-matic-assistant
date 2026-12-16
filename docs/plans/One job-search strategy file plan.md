# Plan: one job-search strategy file

**Decision record:** [ADR 0076](../adr/0076-one-job-search-strategy-file.md) (Accepted).
**Status:** approved December 16, 2026 and being implemented. The vault merge is committed and not
pushed; the repo changes are in this branch.

## Goal

Merge the vault's job-fit recommendations note (`outputs/research/job-fit-recommendations.md`)
into `profile/JobSearch_KeywordStrategy.md`, so targets, reasons and gaps are written once. Keep
the perishable material out of it.

## Scope

| Where | Change |
|---|---|
| Vault (`job-o-matic-vault`) | Merge, delete the old note, fix one README row |
| Repo | ADR 0076, the template, the demo vault, `job-fit-advisor` Step 2, doc references |

No Python changes. No test changes expected (the migration test names the old path as history, and
the `research` output kind stays).

## Steps

### A. Vault (first, on its own branch)

1. **Inventory.** Read both files side by side. For each block of the recommendations note, mark
   it *keep*, *already in the strategy file*, or *drop* using the table in ADR 0076 rule 4.
2. **Check the drop list has a home.** Open the salary note and the market-signals note in
   `outputs/research/`. For each market or salary figure in the old note worth keeping, confirm it
   is there or add it. Do this before anything is deleted.
3. **Write "Who to Target"** at the top of the strategy file, after the opening paragraph:
   - tiers with one line of reasoning each (titles already shown as search strings are named once)
   - the seniority and mentoring rule, written once, with the existing wording as the master copy
   - differentiators as a pointer to `profile show facts` only (decided)
   - a pointer to the signals table for what to skip
4. **Merge the gaps.** Take the old "what to avoid" lines that the signals table lacks and add them
   as rows, labelled Gap, Stretch or Match in the table's own style. Where both sides cover the
   same gap, keep the more specific evidence text and check it against `profile show facts`.
5. **Add the titles only the old note had** to the matching search-string lists, so a role named
   there is also searchable.
6. **Remove, do not copy:** counts typed by hand, certification status, tracker counts, the
   action list, dated leads. Replace a typed count already in the file with a pointer.
7. **Delete** `outputs/research/job-fit-recommendations.md` with `git rm`. Edit the `research/`
   row in `outputs/README.md`.
8. **Check.** Run `python -m jobomatic profile validate` and the private-values check the vault
   uses. Re-read the file once for any number or status typed by hand. Grep the vault for the old
   file name and for stale links.
9. **Commit** in the vault. Do not push until the user says so.

### B. Repo (second, one branch, one PR)

1. **ADR 0076** (written), and its row in `docs/adr/README.md`. Update the 0045 row to say it is
   amended by 0076.
2. **Template** `reference/JobSearch_KeywordStrategy.md`: add "Who to Target" with placeholders;
   note under the signals table that it is the one list of words to spot, with the profile as the
   source for the gaps.
3. **Demo vault** `demo-vault/profile/JobSearch_KeywordStrategy.md`: add a fictional "Who to
   Target" example. No real employer, city or figure.
4. **Skill** `skills/job_fit_advisor/SKILL.md`: Step 1 wording for the file's new section; Step 2
   gets the "profile wins" rule (ADR rule 6). The skill output format does not change.
5. **Docs:** CLAUDE.md line 68, `skills/README.md` (the advisor row and the reference paragraph) and
   the MCP README's Claude-Code-only list get one clause each.
6. **Checks:** `python scripts/check_skill_hardcoding.py` after the `SKILL.md` edit; the full test
   suite; the lint the repo's CI runs. Confirm the pre-commit hook passes (no DOCX or PDF).
7. **PR description:** `ADR: 0076`. Mention the paired vault commit and that it is not pushed
   with this PR.

8. **Salary step** (ADR rule 8): `create-a-cover-letter-...` Step 5.6 reads
   `outputs/research/salary-expectations.md` as well as `SalaryResearch_*.md`.

### Order

A1–A8, then B, then the vault commit is pushed and the PR opened in the same sitting. The advisor
is not run between the vault merge and the PR, because it would read a file the template and skill
do not yet describe.

## Verification

- The strategy file has a "Who to Target" section and one gaps table; no gap is listed twice.
- No hand-typed counts, certification status or tracker figures in the file.
- The old note is gone and nothing in the vault or repo links to it. The migration test still
  passes.
- Running `job-fit-advisor` afterwards gives tiers that match `profile show facts`. If the file
  disagrees, the answer says so.
- `check_skill_hardcoding.py`, tests and CI are green.

## Risks

| Risk | Handling |
|---|---|
| A figure only the old note held is lost | Step A2 runs before the delete; git history keeps the old text |
| The stored tiers lag the profile | "Profile wins" rule in the skill; reviewed when the profile changes |
| Personal detail leaks into the public template or demo | Generic wording only; fictional example; read the diff for names and numbers before the PR |
| The vault and the repo get out of step | One sitting, vault committed first, PR opened straight after |

## Follow-up found in the skills, MCP and web review (December 16, 2026)

- The profile's Known Genuine Gaps are the source for gaps, so ADR rule 3 was reworded and the
  strategy table gained rows for the gaps a posting is likely to name (Dapper, Event Grid,
  Databricks, NGINX).
- A stale PostgreSQL course count in the vault's profile text was corrected from the learning data.
- The cover-letter skill's salary step now reads the standing salary note (ADR rule 8).
- Nothing in the MCP server, the web page or the retrieval index reads the strategy file.

## Decisions (December 16, 2026)

1. A vault commit on `main` is acceptable. It is not pushed until the user says so.
2. "Who to Target" points to `profile show facts` for differentiators; it does not copy them.
3. The dated leads are removed, not kept in a note.
