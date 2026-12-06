"""A tool's output path cannot name a profile file or another kind of file (ADR 0056)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("mcp")

from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402

from jobomatic.interfaces.mcp import server  # noqa: E402

JD = str(Path(__file__).resolve().parent / "fixtures" / "strong-fit-jd.md")


@pytest.mark.parametrize("name", ["stories.yaml", "stories.md", "new-file.md", "STORIES.MD"])
def test_a_tool_cannot_write_into_the_profile(tmp_vault: Path, name: str) -> None:
    stories = tmp_vault / "profile" / "stories.yaml"
    stories.write_text("stories: []\n", encoding="utf-8")
    before = stories.read_bytes()
    target = tmp_vault / "profile" / name
    with pytest.raises(ToolError, match="inside the profile"):
        server.gap_analysis(JD, out=str(target))
    assert stories.read_bytes() == before


def test_a_roundabout_path_into_the_profile_is_refused(tmp_vault: Path) -> None:
    target = tmp_vault / "outputs" / ".." / "profile" / "x.md"
    with pytest.raises(ToolError, match="inside the profile"):
        server.gap_analysis(JD, out=str(target))


@pytest.mark.parametrize(
    ("suffixes", "name"),
    [
        ((".md",), "letter.docx"),
        ((".docx",), "report.md"),
        ((".docx",), "no-suffix"),
        ((".txt", ".docx"), "letter.md"),
    ],
)
def test_the_file_type_must_be_the_tools_own(
    tmp_vault: Path, suffixes: tuple[str, ...], name: str
) -> None:
    with pytest.raises(ToolError, match="must end in"):
        server._checked_out(str(tmp_vault / "outputs" / name), suffixes)


def test_an_ordinary_output_path_is_still_accepted(tmp_vault: Path) -> None:
    target = tmp_vault / "outputs" / "Report.MD"
    assert server._checked_out(str(target), (".md",)) == target.resolve()


@pytest.mark.parametrize("name", ["profile/plan.pdf", "outputs/plan.docx"])
def test_a_learning_plan_output_is_held_to_the_same_rule(tmp_vault: Path, name: str) -> None:
    config = tmp_vault / "outputs" / "role.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(json.dumps({"output": str(tmp_vault / name)}), encoding="utf-8")
    with pytest.raises(ToolError, match="role_json output"):
        server.generate_learning_plan(str(config))
    assert not (tmp_vault / name).exists()
