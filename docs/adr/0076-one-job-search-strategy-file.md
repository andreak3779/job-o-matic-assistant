# 0076 — One job-search strategy file in the vault

**Status:** Accepted. Built (the vault merge, and the template, demo vault and skill in this repo). Amends [0045](0045-personal-reference-material-lives-in-the-vault.md).
Related to [0015](0015-single-outputs-hierarchy.md) and [0071](0071-clearer-outputs-folders.md).

## Context

[0045](0045-personal-reference-material-lives-in-the-vault.md) put the keyword strategy in the
vault at `profile/JobSearch_KeywordStrategy.md`. It holds search strings, the signals to watch for
in postings, and the job-site warnings. The `job-fit-advisor` skill reads it as an input.

A second personal document grew beside it in the vault's `outputs/research/`: a written answer to
"what should I be applying for". It repeats the role tiers, the reasons for them, the seniority
rule and the list of gaps. It also carries market and salary figures, leads seen on one day, a
snapshot of the applications tracker and a short action list. Nothing in the code reads or writes
it. The advisor skill answers inline and says "no file needed", so the file is written by hand in
a session.

The two overlap and have already drifted:

- Each holds role titles and gaps the other lacks, and a later edit to one was not carried to the
  other.
- The seniority paragraph is copied between them.
- The tracker counts in the second went stale within days. The tracker is the source for them.
- The second types course counts, test counts and certification status by hand. 0045 point 5 and
  CLAUDE.md forbid that in skills, and nothing checks it in a markdown file in the vault:
  `profile validate` compares counts in the profile fields, not in these files.

Considered and rejected:

- **Join the two files as they are.** The strategy file would then load market figures, dated
  leads and tracker counts into every advisor run, and the advisor would read the answer it is
  meant to re-derive.
- **Keep both and copy changes across.** That is the drift above, and it relies on someone
  remembering.
- **Move the strategy into `outputs/research/`.** The advisor reads it as an input, and 0045 put
  inputs that describe the candidate under `profile/`.
- **Rename the file.** Its path is named in CLAUDE.md, ADR 0045, `skills/README.md`, the advisor
  skill, the template and the demo vault, and the name still fits.
- **Store the targets as typed profile YAML.** Only one skill reads them, and they are written
  prose with reasons. A schema and a loader would be built for one reader.

## Decision

1. The vault keeps one job-search strategy file, `profile/JobSearch_KeywordStrategy.md`. The path
   and name do not change.
2. It gains a **Who to Target** section ahead of the search strings, holding what is durable:
   - the role tiers, with one line on why each is a fit
   - the seniority and mentoring rule, written once
   - a pointer to the Key Differentiators in `profile show facts`, with no copy of them
3. The profile's **Known Genuine Gaps** (`profile show section "Known Genuine Gaps"`, from
   `skills.yaml`) are the source for what is a gap and for the evidence behind it. In the strategy
   file the existing "Keywords to Watch for in Postings" table is the one list of the *words to
   spot*, marked Gap, Stretch or Match. The separate "what to avoid" list is folded into it, so
   each word appears once. "Who to Target" points to the table and does not repeat it. Where a row
   and the profile disagree, the profile wins (rule 6).
4. The file does **not** hold anything that expires in weeks or has a better source:

   | Left out | Source instead |
   |---|---|
   | Market and salary figures | the vault's salary research note |
   | Leads seen on one day | nowhere; they are dropped, and the tracker records any application |
   | Tracker counts and statuses | `applications list` |
   | Next-step lists | the tracker |
   | Course counts, test counts, certification status | `profile show facts` and `learning stats` |

   Where the file needs one of these it says "check `profile show facts`", as it already does at
   the top. A count the file already typed is replaced by a pointer to `learning lookup`.
5. `outputs/research/job-fit-recommendations.md` is deleted from the vault once its durable parts
   are in the strategy file. Its history stays in the vault's git log. No code writes it, so no
   generator changes. The `research` output kind stays, because the salary notes use it. The
   `research/` row in the vault's `outputs/README.md` stops naming job-fit recommendations.
6. `job-fit-advisor` keeps answering inline and does not write a file. Step 1 still reads the
   strategy file. Step 2 gains one rule: **the profile wins**. If the file's tiers or gaps
   disagree with `profile show facts`, the advisor says so, answers from the profile, and offers
   the edit to the file. It does not edit the file without being asked.
7. The repo's generic template, `reference/JobSearch_KeywordStrategy.md`, gains the same **Who to
   Target** section with placeholders, and its signals table notes that it is the one list of
   words to spot, with the profile as the source for the gaps. `demo-vault/profile/JobSearch_KeywordStrategy.md` gets a fictional filled-in example of
   the section.
8. `create-a-cover-letter-and-tailored-resume-for-job-description` Step 5.6 reads the vault's
   `outputs/research/salary-expectations.md` (the standing market anchors) as well as the newest
   `SalaryResearch_*.md`. It named only the second, and no such file is kept in the vault now, so
   the step ran fresh searches every time. A standing row is reused when it is recent and
   comparable, and cited by file and row. The anchors are mostly senior-titled, so the step says
   they are an upper reference for an intermediate posting. The walk-away minimum still comes from
   `constraints show`, not from this note.
9. The merge is a vault change first and a repo change second, in one session, with no
   advisor run in between. The repo PR holds the ADR, the template, the demo vault and the skill
   step. The vault commit holds the merged file, the deletion and the README row.

## Consequences

- One place to update when targets or gaps change, and the advisor reads one file.
- The market, salary and lead material is no longer kept beside the strategy. A reader who wants
  it looks in the salary note or the tracker. The figures worth keeping moved to the salary note
  before the file was deleted; the dated leads were dropped.
- The file is longer by the "Who to Target" section and shorter by the duplicated gaps, so it stays
  near its present size.
- The advisor now has a stored copy of the tiers it derives, which can lag the profile. Rule 6 is
  the guard, and it relies on the advisor following the skill text. No test covers it.
- Nothing enforces rule 4. The private-values check does not look at prose, so a number typed
  into the file is caught only in review. This is the same gap 0045 recorded.
- The salary step now depends on a second file name. If the salary note is renamed, the step
  falls back to searching, as it did before; nothing fails.
- The template and the demo vault change, which touches the public repo. They stay generic and
  fictional.
- Earlier versions of the removed file stay in the vault's git history. History is not rewritten.
