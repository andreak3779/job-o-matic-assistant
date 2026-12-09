# 0072 — General resumes and letters come as a DOCX and a PDF

**Status:** Accepted. Amends [0068](0068-general-it-resume.md).

## Context

The documents in the vault that are not written for one posting (the general IT resume, the .NET
developer resume and letter, the backend integration resume, the part-time resume and letter) are the
ones uploaded to job sites and sent to recruiters. Some sites and people want a PDF, others a DOCX.
`generate-it-resume` wrote only a DOCX unless `--pdf` was passed, so the folder held a PDF for some
documents and not for others, and a PDF left from an earlier run could be sent after the DOCX had
changed.

## Decision

1. `generate-it-resume`, `generate-profile-resume` and `generate-profile-cover-letter` (and the MCP
   tool `generate_it_resume`) save a PDF beside the DOCX every time. `--no-pdf` (`pdf=false` for the
   tool) skips it, for a machine without LibreOffice. `--pdf` is still accepted and changes nothing.
2. The backend integration resume has no generator. Its PDF is made from the DOCX with the same
   exporter, and the vault's part-time skill passes `--pdf` for the reusable pair.
3. A PDF is always made from the DOCX beside it and replaces the earlier one. Postings are not
   affected: the documents for one application still get a PDF only with `--pdf`.
4. Tests get a stub exporter from `tests/conftest.py`, so none of them starts LibreOffice.

## Consequences

- A fresh run of any general document leaves a matching DOCX and PDF.
- Running the command needs LibreOffice, as `--check-pages` already did, unless `--no-pdf` is given.
- The change to ADR 0068's "one DOCX, no PDF unless asked" is limited to these commands.
