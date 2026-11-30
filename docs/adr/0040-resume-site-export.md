# 0040 — The resume website is fed by a JSON export from the vault

**Status:** Accepted. Built.

## Context

The resume website is a separate public repository: static files, no build step, deployed by hand.
Its resume content is typed into the HTML, and its course list is a hand-converted JSON file. No
code reads the reference files kept beside them. The content has drifted from the profile, and
nothing stops a private field being typed into a public page.

Considered and rejected:

- **Generate the whole page here.** This repo would own another repo's markup and styling.
- **Load the whole resume in the browser.** A failed load leaves a blank page, and tools that do not
  run scripts see no resume.
- **Render the page during deployment.** The published page would never be seen in a diff first.
- **An automatic pull request into the site.** It needs a stored token that can write to a public
  website, to save a copy and a commit.
- **Write to the vault only, and copy by hand.** The manual copy is the step being removed.
- **Site-specific flags on profile entries, or publishing everything public.** The first ties the
  profile model to one website; the second makes a page too long to read.

## Decision

1. `jobo export-resume-site` writes two data files, `resume.json` and `courses.json`, and their
   schemas. This repo owns the data and its schemas; the site owns markup and rendering. This repo
   writes no HTML.
2. A script in the site writes `resume.json` into `index.html`, and the result is committed. The
   deploy workflow fails if the page and the data differ. Only the course list is loaded by the
   browser.
3. The command is a dry run unless `--apply` is given. `--apply` writes to the vault's
   `outputs/profiles/resume-site/`; `--site-dir DIR` also copies the data into `DIR/site/data/` and
   the schemas into `DIR/schemas/`. It refuses a folder that is not the site, and it never runs git.
4. Input is the public view of the profile ([0018](0018-visibility-declared-in-the-model.md)) and
   the imported learning data ([0017](0017-learning-import-pipeline.md)). No visibility rule
   changes, so contact fields, education and legacy roles are never exported. The site does not add
   them by hand either; its training section holds only online course history.
5. The vault's `profile/resume-site.yaml` chooses sections, skills and role bullets, may exclude
   courses, and holds the text written only for the site (tagline, highlights, summary cards). It
   cannot make a private profile field public. The profile's differentiators are working notes and
   are not exported. Unknown keys, and picks that match nothing, are errors
   ([0007](0007-fail-loud-on-malformed-input.md)). Without the file only the course list is
   exported. A skill is published as the profile writes it: detail in parentheses may be dropped,
   but not a word saying it was learned in a course or lab. Certification verification links are
   left out unless `certification_links` is true, because a link can hold an account name.
6. The first version publishes every completed Pluralsight course and lab: title, kind, link and
   topic only. A link must be an `https` address on `app.pluralsight.com`. Microsoft Learn is left
   for later.
7. Privacy checks fail closed. Fields are allowlisted. The output, site-only text included, is
   scanned by `privacy.guard` (allowing only the candidate's own LinkedIn link), for the profile's
   own email and phone, and for the email, phone and name entries of the vault's private list,
   allowing the current name, and inside a verification link that was asked for. It is also scanned
   for what the public view leaves out but free text could name: schools, employers shown only
   privately, and the transcript share id. With `--site-dir`, every file the site publishes is
   scanned the same way, apart from the data files being replaced. Any finding means nothing is written, and findings
   never show the matched text. A general-pattern match lying wholly inside a UUID (a lab link
   ends in one) is not a finding; the private values are searched for everywhere. A missing private
   list, or one whose names all contain part of the current name, is a warning ([0007](0007-fail-loud-on-malformed-input.md)). The site's deploy workflow also checks
   for email address and phone number patterns; it holds no private values.
8. Each data file carries a `schema_version`; a breaking change raises it. The deploy workflow
   validates the data against the schemas and checks that topic ids are unique, which the schema
   cannot express. Output is ordered, with no timestamps or profile fingerprint, so the same data
   gives the same bytes.
9. The vault is the only source. The site's old reference resume and course history files are
   deleted, not regenerated.

## Consequences

- Updating the site stays a deliberate act: import, export, render, read the diff, commit, deploy.
- The resume is static HTML. Only the course list needs JavaScript.
- The site gains a render script, which loosens its "no build step" rule. The output is committed,
  so the deploy still publishes files as they are.
- A schema change needs a pull request in each repo, and the site must reject a version it does not
  know with a clear message.
- Education appears on documents sent to employers but not on the website.
- The export files have fixed names, with git as their history, unlike the dated drafts in
  [0015](0015-single-outputs-hierarchy.md).
- Topic names come from the learning data and contain punctuation, so the export supplies a safe,
  unique id for each topic.
- An item without a link is left out, and one with several topics is listed under its first; the
  run says so. An item without a topic is listed under "Other".
- An export with no items is an error, so empty learning data cannot blank the website.
- The checks catch known values and patterns only. Reading the diff before committing is still
  needed.
- There is no MCP tool for the export. It writes into a checkout of another repository, and its
  result is meant to be read as a diff before it is committed, so it runs from the command line.
