# 0056 — An MCP output path cannot name a profile file or another kind of file

**Status:** Accepted. Built. Amends [0020](0020-mcp-server-for-claude-desktop.md).

## Context

The access policy lets the server write the story bank, so that interview prep can update it. The
same policy checked every tool's `out` argument, so any tool could be told to write its report over
the story bank, and the profile then no longer loaded. The caller is a model that reads job
postings, which are text from outside.

Considered and rejected:

- **Remove the story bank from the policy's write roots.** The policy module is written by the
  author; the rule below holds without changing it.
- **Refuse to overwrite any existing file.** Generating a document again would stop working.

## Decision

1. A path a caller gives for output (`out`, and a learning-plan config's `output`) may not be inside
   the profile.
2. It must end in the file type the tool writes: `.md` for reports and profile drafts, `.docx` for
   documents, `.txt` or `.docx` for the job-site letter, `.pdf` for a learning plan.

Interview prep still updates the story bank itself when asked with `update_star_bank`.

## Consequences

An `out` without the expected ending is now refused. A tool can still overwrite an existing file of
its own type outside the profile.
