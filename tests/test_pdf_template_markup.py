"""Text in a learning-plan config is text, not markup."""

from __future__ import annotations

import json
import struct
import zlib
from pathlib import Path

import pytest

pytest.importorskip("reportlab")

from jobomatic.documents.adapters import pdf_template  # noqa: E402

EXAMPLE = Path(__file__).resolve().parents[1] / "templates" / "roles" / "_example.json"


def _png(path: Path) -> Path:
    """A valid 4x4 PNG, written without any imaging library."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    rows = b"".join(b"\x00" + b"\xff\x00\x00" * 4 for _ in range(4))
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )
    return path


def _config(tmp_path: Path, **changes: object) -> Path:
    cfg = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    cfg["output"] = str(tmp_path / "plan.pdf")
    cfg.update(changes)
    path = tmp_path / "role.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    return path


@pytest.mark.parametrize("field", ["about_text", "footer", "urgency_text"])
def test_an_image_tag_in_the_text_does_not_embed_the_file(tmp_path: Path, field: str) -> None:
    picture = _png(tmp_path / "secret.png")
    tag = f'<img src="{picture}" width="40" height="40"/>'
    plan = pdf_template.render_config_file(_config(tmp_path, **{field: f"before {tag} after"}))
    assert b"/Subtype /Image" not in plan.read_bytes()


def test_an_image_tag_in_a_course_or_a_heading_does_not_embed_the_file(tmp_path: Path) -> None:
    tag = f'<img src="{_png(tmp_path / "secret.png")}" width="40" height="40"/>'
    cfg = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    cfg["plan"][0]["heading"] = tag
    cfg["plan"][1]["title"] = tag
    cfg["plan"][1]["gap"] = tag
    cfg["banner"]["title"] = tag
    cfg["legend"][0]["label"] = tag
    plan = pdf_template.render_config_file(_config(tmp_path, **cfg))
    assert b"/Subtype /Image" not in plan.read_bytes()


def test_the_formatting_tags_the_plans_use_still_work() -> None:
    assert pdf_template._text("<b>Gap:</b> one<br/>two <i>three</i>") == (
        "<b>Gap:</b> one<br/>two <i>three</i>"
    )


@pytest.mark.parametrize(
    "markup",
    [
        '<img src="/x.png"/>',
        '<font size="40">x</font>',
        '<a href="file:///x">x</a>',
        "<para>x</para>",
    ],
)
def test_any_other_tag_is_shown_as_text(markup: str) -> None:
    shown = pdf_template._text(markup)
    assert "<" not in shown.replace("<b>", "").replace("</b>", "")
    assert shown.startswith("&lt;")


def test_an_ampersand_and_an_unknown_placeholder_are_shown() -> None:
    assert (
        pdf_template._text("Q&A for <pluralsight-user>") == "Q&amp;A for &lt;pluralsight-user&gt;"
    )


def test_a_quote_in_an_address_cannot_end_the_link_attribute() -> None:
    link = pdf_template._link('https://example.com/"><img src="/x.png"/>')
    assert link.count('href="') == 1
    assert "&quot;" in link
    assert "<img" not in link


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/a",
        "http://example.com",
        "HTTPS://EXAMPLE.COM",
        "outputs/Gap.md",
        "../CHANGELOG.md",
        "Gap_Analysis.md",
    ],
)
def test_web_addresses_and_relative_paths_are_accepted(tmp_path: Path, url: str) -> None:
    cfg = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    cfg["key_links"] = [{"label": "Link", "url": url}]
    pdf_template.render_config_file(_config(tmp_path, **cfg))


@pytest.mark.parametrize(
    "url",
    ["file:///etc/passwd", "javascript:alert(1)", "data:text/html,x", "ftp://host/x", "C:\\x"],
)
def test_any_other_kind_of_address_is_refused_before_anything_is_written(
    tmp_path: Path, url: str
) -> None:
    cfg = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    cfg["plan"][1]["url"] = url
    with pytest.raises(ValueError, match="http"):
        pdf_template.render_config_file(_config(tmp_path, **cfg))
    assert not (tmp_path / "plan.pdf").exists()


def test_a_key_link_address_is_checked_too(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="key_links"):
        pdf_template.render_config_file(
            _config(tmp_path, key_links=[{"label": "x", "url": "file:///etc/passwd"}])
        )


def test_the_output_path_is_expanded_where_the_server_checks_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home, elsewhere = tmp_path / "home", tmp_path / "cwd"
    home.mkdir()
    elsewhere.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.chdir(elsewhere)
    cfg_path = _config(tmp_path, output="~/plans/plan.pdf")
    written = pdf_template.render_config_file(cfg_path)
    assert written == home / "plans" / "plan.pdf"
    assert written.exists()
    assert list(elsewhere.iterdir()) == []
