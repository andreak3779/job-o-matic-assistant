# 0046 — One current draft per platform, committed to the vault by the generator

**Status:** Accepted. Built. Amends [0015](0015-single-outputs-hierarchy.md).

## Context

[0015](0015-single-outputs-hierarchy.md) writes each profile update draft to
`outputs/profiles/<platform>/<YYYY-MM-DD>.md`. The vault is a git repository with a private remote
and tracks these files, so every version is kept twice: once as a new dated file with its sidecars,
and again in git history.

The dated files pile up. Finding the current text means picking the newest name, comparing two
versions means diffing two files, and a draft reaches the remote only if someone remembers to
commit it. One-off write-ups (project entries, posts) sit in the same folders with similar dated
names.

Considered and rejected:

- **Keep dated files and add a `current.md` copy.** Two copies of one text, and the pile remains.
- **Leave committing to the user.** The next run would overwrite a version that was never
  committed, which a dated name used to prevent from one day to the next.
- **Commit and push.** A generator would need the network and would send text to the remote before
  anyone had read it.

## Decision

1. The five presence generators (LinkedIn, GitHub, Jobgether, Indeed and ZipRecruiter,
   Pluralsight) write `outputs/profiles/<platform>/current.md`, overwriting it. Sidecars follow the
   name: `current.md.meta.json`, and for LinkedIn `current.raw-inputs.json`.
2. After writing, the generator commits those files in the vault. It commits them by path, so other
   changes in the vault, staged or not, stay as they were. It never pushes and never skips hooks.
3. Before writing, if any of those files has uncommitted changes (including being untracked), the
   generator commits them as they are. If that commit fails, it stops and writes nothing.
4. If the commit after writing fails, the draft stays on disk and the result carries a warning.
5. It commits only when the vault root is the top level of its own git repository. Otherwise (no
   git, or a vault inside another repository, as `demo-vault/` is inside this one) it writes the
   files, commits nothing and says so. It then overwrites without keeping the earlier version.
6. `--out` writes to the path given and runs no git.
7. The CLI and the MCP tools behave the same, since both go through one writer.
8. A presence skill that writes `current.md` itself, without the command, is told to follow
   points 2 and 3.
9. One-off write-ups are kept by hand, without dates in their names, in
   `profiles/<platform>/projects/` and `profiles/<platform>/posts/`, each image beside its
   write-up. No generator writes there.
10. The existing vault is moved once, by hand: generate each `current.md`, move the write-ups, then
   delete the dated drafts and their sidecars. History is not rewritten.

`outputs/profiles/resume-site/` ([0040](0040-resume-site-export.md)) already uses fixed names and
is unchanged; that export still runs no git. Other output kinds keep their dated folders.

## Consequences

- `git log -p -- outputs/profiles/<platform>/current.md` is the version history. Versions from
  before the move are under their old names: `git log -- outputs/profiles/<platform>/`.
- `current.md` is the latest draft, not proof of what is published on the site. Hand edits made
  there are committed by the next run, then replaced.
- Every successful run adds a commit, even when only the generation time in the sidecar changed.
- Commits stay local until someone pushes, so the remote can be behind.
- This is the first time the code runs git. A run needs `git` and a commit identity to record
  history, and the MCP server now writes commits to the vault.
- For a draft a skill writes itself, nothing in code enforces the commits.
- A second run on the same day no longer replaces the first without a trace.
