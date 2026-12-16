# Architecture Decision Records

Short records of the decisions that shape job-o-matic-assistant, in the order they
were made. Each follows the same shape: Context (the problem, as it was
actually encountered), Decision, Consequences (including the ones we
accepted rather than solved).

**Older paths.** Records written before the November 2026 restructure name files by their earlier
locations. Today `mcp_server/` is `src/jobomatic/interfaces/mcp/`, `shared/` and the three
`project-*` folders are modules under `src/jobomatic/`, the skills are in `skills/`, and the
command `claude-jobs` is `jobo`. ADR [0016](0016-modular-monolith-ports-and-adapters.md) describes
the current layout. A record is not rewritten after the fact; where a decision was replaced, its
status below says so.

| # | Decision | Status |
| --- | --- | --- |
| [0001](0001-deterministic-fit-engine.md) | Deterministic fit-rating engine instead of an LLM call | Accepted |
| [0002](0002-mcp-thin-adapter-over-cli.md) | MCP server is a thin adapter over the CLI, not independent logic | Accepted; amended by [0028](0028-structured-command-results-for-cli-and-mcp.md) (it calls the commands, not the command line) |
| [0003](0003-fit-gate-enforced-at-mcp-boundary.md) | Fit gate enforced in code at the MCP boundary | Accepted; now enforced in `gate.py`, and run inside each command ([0028](0028-structured-command-results-for-cli-and-mcp.md)) |
| [0004](0004-stdio-only-transport.md) | stdio transport only — no network-facing MCP server | Accepted (revisit if a LAN setup is built) |
| [0005](0005-container-data-via-bind-mount.md) | Container built from code only; personal data reaches it via bind mount | Accepted |
| [0006](0006-separate-project-domains.md) | Three separate project domains instead of one flat structure | Superseded by [0016](0016-modular-monolith-ports-and-adapters.md) |
| [0007](0007-fail-loud-on-malformed-input.md) | Fail loud on malformed input; never silent fallback | Accepted |
| [0008](0008-location-eligibility-in-fit-rating.md) | Location and work-arrangement rules are part of the fit rating | Accepted |
| [0009](0009-skill-terms-from-sentence-bullets.md) | Sentence-style JD bullets are scored by extracting skill terms | Accepted |
| [0010](0010-applications-log-event-sourced-explicit-applied.md) | Applications log is tracked and append-only; "applied" is only ever set explicitly | Accepted |
| [0011](0011-salary-screen-flag-not-pass.md) | Salary screen is a flag the user confirms past, not a Pass; minimums stay private | Accepted |
| [0012](0012-evidence-retrieval-advisory.md) | Evidence retrieval (embeddings + keywords) is advisory and never changes the fit rating | Accepted; implementation replaced by [0019](0019-retrieval-module-and-sqlite-index.md) |
| [0013](0013-code-and-vault-split-into-two-repos.md) | Code and personal data live in two repos (private vault + code repo) | Accepted |
| [0014](0014-typed-profile-store-and-rag-index-replace-bundles.md) | A typed profile store plus a retrieval index replace bundles | Accepted |
| [0015](0015-single-outputs-hierarchy.md) | One outputs hierarchy, built by one module | Accepted; amended by [0046](0046-one-current-draft-per-platform.md) (profile drafts) |
| [0016](0016-modular-monolith-ports-and-adapters.md) | Modular monolith built as ports and adapters | Accepted |
| [0017](0017-learning-import-pipeline.md) | Learning history comes from imports, not hand-kept markdown | Accepted |
| [0018](0018-visibility-declared-in-the-model.md) | Visibility is declared in the model, not repeated in the data | Accepted |
| [0019](0019-retrieval-module-and-sqlite-index.md) | Retrieval is its own module, with a SQLite index (FTS5 + sqlite-vec) and a pure scoring function | Accepted |
| [0020](0020-mcp-server-for-claude-desktop.md) | The MCP server for Claude Desktop: a written access policy, evidence without private prose, skills as prompts | Accepted |
| [0021](0021-fit-rating-weights-core-requirements.md) | The fit rating weights core requirements over tail ones, adds a "Worth a try" tier, and lets the user confirm past the gate | Proposed |
| [0022](0022-umbrella-skills-scored-by-their-parts.md) | Umbrella skills such as AI are scored by evidence in their parts | Accepted |
| [0023](0023-soft-skills-are-a-separate-unscored-block.md) | Soft skills are a separate block that is listed but not scored | Accepted |
| [0024](0024-resume-page-budget.md) | The deterministic resume is trimmed to a page budget, and real pages are measured on request | Accepted |
| [0025](0025-simple-web-ui.md) | Simple web UI: standalone pages plus a local, loopback-only web UI for the MCP tools, all in the job-o-matic look | Accepted (built: the shared look, the restyled Pluralsight page and `jobo web`); amended by [0074](0074-pluralsight-history-read-by-position-and-header.md) (the web page reads a pasted table) |
| [0026](0026-guided-setup-and-pre-1-0-status.md) | Setup is one guided path with scripts, and the project says it is pre-1.0 | Accepted |
| [0027](0027-relative-paths-resolve-against-the-current-folder.md) | Relative paths resolve against the current folder, and the error says where it looked | Accepted |
| [0028](0028-structured-command-results-for-cli-and-mcp.md) | Commands return structured results that the CLI and the MCP server render, instead of the MCP server reading printed output | Accepted |
| [0029](0029-remove-the-legacy-explicit-root-layout.md) | Remove the legacy explicit-root layout from the path module and the commands | Accepted |
| [0030](0030-finish-the-claude-jobs-rename.md) | Finish the rename from claude-jobs to job-o-matic: command alias, environment variables, docstrings | Accepted |
| [0031](0031-one-canonical-skills-location.md) | One canonical location for the skills, so the MCP server does not depend on symlinks | Accepted |
| [0032](0032-tiered-git-hooks.md) | Tiered git hooks: a fast check on commit, the full suite on push and in CI | Accepted |
| [0033](0033-python-version-support-and-ci-matrix.md) | Which Python versions are supported, and what CI tests | Accepted |
| [0034](0034-dependabot-for-the-lock-and-the-actions.md) | Dependabot keeps the lock file and the Actions current | Accepted |
| [0035](0035-render-tools-for-claude-desktop.md) | Claude Desktop writes tailored documents through render tools (schema, draft, render), gated like the generators, instead of only the rule-based generators | Accepted |
| [0036](0036-resume-selected-projects-section.md) | The resume has a Selected Projects section: pinned projects first, the best match next, trimmed after the roles | Accepted |
| [0037](0037-a-thin-read-needs-the-users-yes.md) | A Strong or Good rating that rests on a thin read of the posting needs the user's explicit yes before documents are generated | Accepted |
| [0038](0038-some-of-lists-and-especially-wanted-skills.md) | A "some of" list is one requirement shown name by name; a skill the posting says it especially wants is required | Accepted |
| [0039](0039-overview-only-skills-are-not-evidence.md) | A gap marked `evidence: overview` gets nothing from coursework or keywords; real work still counts | Accepted |
| [0040](0040-resume-site-export.md) | The resume website is fed by a JSON export from the vault, chosen by a curation file and checked for private values before anything is written | Accepted |
| [0041](0041-back-end-only-skills.md) | A gap marked `applies_to: back-end` gets only coursework when a posting asks for the skill on the back end | Accepted; amended by [0044](0044-back-end-asks-in-sentences-and-quotes.md) |
| [0042](0042-rudimentary-production-use.md) | A gap marked `production_use: rudimentary` gets nothing from employment; portfolio work and coursework still count | Accepted |
| [0043](0043-project-showcases.md) | A project can list the skills it `showcases`; it is then cited first for them | Accepted; amended by [0044](0044-back-end-asks-in-sentences-and-quotes.md) |
| [0044](0044-back-end-asks-in-sentences-and-quotes.md) | A back-end ask also covers a line rated whole, and chooses no work or project for a cover letter | Accepted |
| [0045](0045-personal-reference-material-lives-in-the-vault.md) | Reference material that describes the candidate lives in the vault; the repo keeps a template and a fictional example | Accepted; amended by [0076](0076-one-job-search-strategy-file.md) (what the strategy file holds) |
| [0046](0046-one-current-draft-per-platform.md) | One current draft per platform, committed to the vault by the generator | Accepted |
| [0047](0047-evidence-grouped-by-source.md) | Evidence results are listed as work, portfolio and coursework, with the profile's overview-only and rudimentary marks | Accepted |
| [0048](0048-higher-bar-without-a-searched-word.md) | A retrieval result that holds none of the searched words needs a higher score | Accepted |
| [0049](0049-neighbouring-skills-are-not-the-same-skill.md) | A broader or neighbouring wording is not the same skill | Accepted |
| [0050](0050-integration-wording-and-name-variants.md) | Integration work, "SOA" and plural "APIs" are matched | Accepted |
| [0051](0051-arrangement-lines-and-slash-names.md) | A work-arrangement line is not a skill, and "PL/SQL" is one name | Accepted |
| [0052](0052-list-rows-claim-evidenced-names.md) | A list requirement claims only the names with evidence | Accepted |
| [0053](0053-shared-skill-links.md) | One list of how skill names relate, read by the rating and by search | Accepted |
| [0054](0054-owasp-needs-its-name.md) | Only its name shows OWASP, and general security wording is not API security | Accepted |
| [0055](0055-security-testing-is-not-guidance.md) | Following security guidance is not security testing | Accepted |
| [0056](0056-mcp-output-paths.md) | An MCP output path cannot name a profile file or another kind of file | Accepted |
| [0057](0057-linkedin-role-bullets.md) | A role can carry its own LinkedIn bullets | Accepted |
| [0058](0058-confirmed-name-links.md) | Names the author confirmed as the same skill | Accepted |
| [0059](0059-microsoft-365-names.md) | Abbreviations of Microsoft 365 and Office 365 are the same name, not each other | Accepted |
| [0060](0060-listed-sentences-are-separate-requirements.md) | A sentence that lists names asks for each name | Accepted |
| [0061](0061-describing-words-and-name-pairs.md) | Describing words are not a different skill | Accepted |
| [0062](0062-how-much-and-which-side-are-lead-in-words.md) | How much and which side are lead-in words | Accepted |
| [0063](0063-a-word-that-names-no-skill-does-not-carry-a-line.md) | A word that names no skill does not carry a line | Accepted |
| [0064](0064-older-work-is-not-coursework.md) | A name used in older work is not shown as coursework; Linux and Unix are a choice | Accepted |
| [0065](0065-headings-made-of-skills-words.md) | A heading made of skills words opens the requirements | Accepted |
| [0066](0066-an-unread-posting-is-not-a-pass.md) | An unread posting is not a Pass | Accepted |
| [0067](0067-screening-questions-and-choices.md) | Screening questions list years; "either … or" is a choice | Accepted |
| [0068](0068-general-it-resume.md) | The general IT resume is built from the profile and replaces the last one | Accepted |
| [0069](0069-wordings-one-posting-misread.md) | Four wordings one posting showed being misread | Accepted |
| [0070](0070-compact-edition-korn-and-aix.md) | SQL Server Compact is not T-SQL; a negated name is not evidence; Korn shell and AIX are read | Accepted |
| [0071](0071-clearer-outputs-folders.md) | Output folders are named for what they hold | Accepted |
| [0072](0072-general-resumes-come-as-docx-and-pdf.md) | General resumes and letters come as a DOCX and a PDF | Accepted |
| [0073](0073-code-quality-wording-is-not-a-skill.md) | Wording about code quality is not a skill | Accepted |
| [0074](0074-pluralsight-history-read-by-position-and-header.md) | The Pluralsight history page is read by position and header; the web page reads a pasted table | Accepted; amends [0025](0025-simple-web-ui.md) |
| [0075](0075-list-headers-and-vendor-names.md) | A list header is not a skill, and what a posting names must reach the rating | Accepted |
| [0076](0076-one-job-search-strategy-file.md) | One job-search strategy file in the vault: targets, reasons and gaps written once; dated material stays out | Accepted; amends [0045](0045-personal-reference-material-lives-in-the-vault.md) |
