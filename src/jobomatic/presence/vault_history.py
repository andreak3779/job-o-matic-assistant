"""Keep each version of a profile draft in the vault's git history (ADR 0046).

A draft is written over the one before it, so git is what keeps the earlier text. This commits the
files it is given, by path, and nothing else: other changes in the vault stay as they were, staged
or not. It never pushes and never skips hooks.

It commits only when the vault is the top level of its own repository. A vault inside another
repository (``demo-vault/`` is inside the code repository) must never add commits to that one.
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Sequence
from pathlib import Path

# A commit that waits for a passphrase or a stuck hook must end as an error, not a hang.
_TIMEOUT_SECONDS = 60
# Set by git for the repository it is running in, for example inside a hook. Left in place they
# would point these commands at that repository instead of the vault.
_REPOSITORY_VARIABLES = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_DIR",
    "GIT_INDEX_FILE",
    "GIT_NAMESPACE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_WORK_TREE",
)


class HistoryError(RuntimeError):
    """Git could not say what has changed, or could not commit it."""


def _git(root: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if k not in _REPOSITORY_VARIABLES}
    env["GIT_LITERAL_PATHSPECS"] = "1"
    env["GIT_TERMINAL_PROMPT"] = "0"
    try:
        done = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            errors="replace",
            stdin=subprocess.DEVNULL,
            timeout=_TIMEOUT_SECONDS,
            env=env,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise HistoryError(f"git did not run: {exc}") from exc
    if done.returncode != 0:
        said = (done.stderr or done.stdout).strip()
        raise HistoryError(said or f"git {args[0]} exited with {done.returncode}")
    return done.stdout


def is_repository(root: Path) -> bool:
    """True when ``root`` is the top level of its own git repository (and git can be run)."""
    try:
        top = _git(root, "rev-parse", "--show-toplevel")
    except HistoryError:
        return False
    return Path(top.rstrip("\n")).resolve() == root.resolve()


def commit(root: Path, files: Sequence[Path], message: str) -> bool:
    """Commit whichever of ``files`` differ from the last commit. False when none do.

    An untracked or ignored file counts as different. An ignored one then fails to be added,
    which raises: it has no history, so it must not be reported as kept.
    """
    changed = [
        str(path)
        for path in files
        if _git(
            root, "status", "--porcelain", "--untracked-files=all", "--ignored", "--", str(path)
        )
    ]
    if not changed:
        return False
    _git(root, "add", "--", *changed)
    _git(root, "commit", "--quiet", "--message", message, "--", *changed)
    return True
