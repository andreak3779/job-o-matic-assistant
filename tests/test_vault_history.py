"""A profile draft is one file per platform, and the vault's git history keeps its versions."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from jobomatic import paths
from jobomatic.presence import linkedin, pluralsight, vault_history


def git(root: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    )
    return done.stdout


@pytest.fixture(autouse=True)
def _no_personal_git_setup(monkeypatch: pytest.MonkeyPatch) -> None:
    """Neither the developer's git settings nor a surrounding hook may reach these repositories."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for name in vault_history._REPOSITORY_VARIABLES:
        monkeypatch.delenv(name, raising=False)


def make_repository(root: Path) -> None:
    git(root, "init", "--quiet")
    git(root, "config", "user.name", "Test")
    git(root, "config", "user.email", "test@example.com")
    git(root, "add", "--all")
    git(root, "commit", "--quiet", "--message", "start")


@pytest.fixture
def vault() -> Path:
    root = paths.vault_root()
    make_repository(root)
    return root


def subjects(root: Path) -> list[str]:
    return git(root, "log", "--format=%s").splitlines()


def committed_files(root: Path) -> list[str]:
    return git(root, "show", "--name-only", "--format=", "HEAD").split()


def levels(result) -> list[str]:  # type: ignore[no-untyped-def]
    return [m.level for m in result.messages]


def test_a_draft_and_its_sidecars_are_committed(vault: Path) -> None:
    result = linkedin.run()
    assert result.status == "ok" and levels(result) == ["log"]
    assert subjects(vault)[0] == "profiles(linkedin): new draft"
    assert sorted(committed_files(vault)) == [
        "outputs/profiles/linkedin/current.md",
        "outputs/profiles/linkedin/current.md.meta.json",
        "outputs/profiles/linkedin/current.raw-inputs.json",
    ]


def test_hand_edits_are_committed_before_they_are_overwritten(vault: Path) -> None:
    result = pluralsight.run()
    assert result.data is not None
    draft = result.data.draft
    draft.write_text("my own words\n", encoding="utf-8")

    pluralsight.run()

    kept = git(vault, "log", "--format=%H", "--grep", "keep changes").split()
    assert len(kept) == 1
    shown = git(vault, "show", f"{kept[0]}:outputs/profiles/pluralsight/current.md")
    assert shown == "my own words\n"
    assert draft.read_text(encoding="utf-8") != "my own words\n"


def test_other_changes_in_the_vault_are_left_as_they_were(vault: Path) -> None:
    (vault / "staged.txt").write_text("staged\n", encoding="utf-8")
    git(vault, "add", "staged.txt")
    (vault / "loose.txt").write_text("loose\n", encoding="utf-8")

    pluralsight.run()

    status = git(vault, "status", "--porcelain", "--", "staged.txt", "loose.txt").splitlines()
    assert sorted(status) == ["?? loose.txt", "A  staged.txt"]
    assert "staged.txt" not in committed_files(vault)


def test_a_path_given_with_out_is_not_committed(vault: Path) -> None:
    before = subjects(vault)
    result = pluralsight.run(vault / "elsewhere.md")
    assert result.status == "ok" and result.messages == ()
    assert subjects(vault) == before


def test_a_vault_inside_another_repository_commits_nothing(tmp_path: Path) -> None:
    root = paths.vault_root()
    make_repository(root.parent)
    before = subjects(root.parent)

    result = pluralsight.run()

    assert result.status == "ok" and levels(result) == ["note"]
    assert subjects(root.parent) == before


def test_a_vault_without_git_still_gets_its_draft() -> None:
    result = pluralsight.run()
    assert result.status == "ok" and levels(result) == ["note"]
    assert result.data is not None and result.data.draft.is_file()


def test_a_surrounding_repository_variable_does_not_redirect_the_commit(
    vault: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    other = tmp_path / "other"
    other.mkdir()
    (other / "a.txt").write_text("a\n", encoding="utf-8")
    make_repository(other)
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))

    pluralsight.run()

    monkeypatch.delenv("GIT_DIR")
    assert subjects(other) == ["start"]
    assert subjects(vault)[0] == "profiles(pluralsight): new draft"


def refuse_commits(root: Path) -> None:
    hook = root / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\necho refused by hook >&2\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)


def test_when_the_new_draft_cannot_be_committed_it_stays_with_a_warning(vault: Path) -> None:
    refuse_commits(vault)
    result = pluralsight.run()
    assert result.status == "ok" and levels(result) == ["warning"]
    assert "refused by hook" in result.messages[0].text
    assert result.data is not None and result.data.draft.is_file()


def test_when_hand_edits_cannot_be_committed_nothing_is_overwritten(vault: Path) -> None:
    result = pluralsight.run()
    assert result.data is not None
    draft = result.data.draft
    draft.write_text("my own words\n", encoding="utf-8")
    refuse_commits(vault)

    again = pluralsight.run()

    assert again.status == "error" and again.written == ()
    assert draft.read_text(encoding="utf-8") == "my own words\n"


def test_an_ignored_draft_is_never_overwritten_as_if_it_were_kept(vault: Path) -> None:
    (vault / ".gitignore").write_text("outputs/\n", encoding="utf-8")
    first = pluralsight.run()
    assert levels(first) == ["warning"]
    assert pluralsight.run().status == "error"
