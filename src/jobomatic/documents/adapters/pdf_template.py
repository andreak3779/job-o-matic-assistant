"""
Learning Plan PDF Generator

Data-driven engine: reads role-specific content from
a role config JSON and renders a Learning Plan PDF.

Workflow:
  1. Create or update a role config (copy `templates/roles/_example.json`
     and fill in).
  2. Run:  jobo generate-learning-plan <your-role>.json
  3. PDF is written to the path declared in the JSON's `output` key. A relative path is inside
     the vault's `outputs/` folder, not the folder the command is run from.

The PDF layout (colours, styles, card grid, page structure) is
defined here and is intentionally NOT editable per role — only data
is role-specific. See `skills/learning_plan_gap_analysis/SKILL.md`
for how role configs are produced.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    Flowable,
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from jobomatic.paths import resolve_output_path

__version__ = "0.9.0"

# ── Palette (whitelisted for `color` keys in role JSON) ──────────────────────
PALETTE: dict[str, colors.Color] = {
    "NAVY": colors.HexColor("#1B2A4A"),
    "RED": colors.HexColor("#DC2626"),
    "AMBER": colors.HexColor("#D97706"),
    "GREEN": colors.HexColor("#16A34A"),
    "PURP": colors.HexColor("#7C3AED"),
    "BLUE": colors.HexColor("#2563EB"),
    "LGRAY": colors.HexColor("#F1F5F9"),
    "MGRAY": colors.HexColor("#CBD5E1"),
    "WHITE": colors.white,
}


# ── Styles ──────────────────────────────────────────────────────────────────
def _S(name, **kw):
    return ParagraphStyle(name, **kw)


title_s = _S(
    "T",
    fontName="Helvetica-Bold",
    fontSize=18,
    textColor=PALETTE["WHITE"],
    alignment=TA_CENTER,
    spaceAfter=8,
)
_SUBTITLE_TEXT = colors.HexColor("#BFDBFE")
_BODY_TEXT = colors.HexColor("#1E293B")
_NOTE_TEXT = colors.HexColor("#64748B")
_LINK_TEXT = PALETTE["BLUE"]
_WARN_TEXT = PALETTE["RED"]

sub_s = _S(
    "Su",
    fontName="Helvetica",
    fontSize=9.5,
    textColor=_SUBTITLE_TEXT,
    alignment=TA_CENTER,
    spaceAfter=4,
)
body_s = _S("Bo", fontName="Helvetica", fontSize=9, textColor=_BODY_TEXT, leading=14)
link_s = _S("Li", fontName="Helvetica", fontSize=8, textColor=_LINK_TEXT, leading=13)
note_s = _S("No", fontName="Helvetica-Oblique", fontSize=8, textColor=_NOTE_TEXT, leading=12)
warn_s = _S("Wa", fontName="Helvetica-Bold", fontSize=9, textColor=_WARN_TEXT, leading=13)
sec_s = _S(
    "Se",
    fontName="Helvetica-Bold",
    fontSize=13,
    textColor=PALETTE["NAVY"],
    spaceBefore=14,
    spaceAfter=5,
)
ssec_s = _S(
    "SS",
    fontName="Helvetica-Bold",
    fontSize=10,
    textColor=PALETTE["BLUE"],
    spaceBefore=10,
    spaceAfter=3,
)


about_bullet_s = _S(
    "AB",
    parent=body_s,
    leftIndent=14,
    bulletIndent=3,
    bulletFontName="Helvetica",
    bulletFontSize=9,
    spaceAfter=3,
)

# Compact styles for the "Recently Completed" section, which is set in two columns.
cbody_s = _S("CBo", fontName="Helvetica", fontSize=7.5, textColor=_BODY_TEXT, leading=10)
clink_s = _S("CLi", fontName="Helvetica", fontSize=7, textColor=_LINK_TEXT, leading=9.5)
cnote_s = _S("CNo", fontName="Helvetica-Oblique", fontSize=7, textColor=_NOTE_TEXT, leading=9)


def _badge(label, colour, size=8):
    return _S(f"b{label}-{size}", fontName="Helvetica-Bold", fontSize=size, textColor=colour)


def _c(name: str) -> colors.Color:
    """Resolve a whitelisted palette name → reportlab Color. Unknown → ValueError."""
    if name not in PALETTE:
        raise ValueError(f"Unknown color '{name}'. Allowed: {sorted(PALETTE)}")
    return PALETTE[name]


# ── Config text ─────────────────────────────────────────────────────────────
# Text in a role config is read as ReportLab markup, so a tag in it does what the tag says: an
# ``<img src="/some/file.png">`` puts that image into the PDF. Configs are data, and a config may
# come from a file the user did not write, so every piece of text is escaped except the few
# formatting tags the real plans use.
_FORMATTING_TAGS_RE = re.compile(r"&lt;(/?(?:b|i)|br/)&gt;")


def _plain(value: object) -> str:
    """``value`` as text with nothing in it read as markup."""
    return html.escape(str(value), quote=False)


def _text(value: object) -> str:
    """``value`` as text for a paragraph: ``<b>``, ``<i>`` and ``<br/>`` work, nothing else does."""
    return _FORMATTING_TAGS_RE.sub(r"<\1>", _plain(value))


def _link(url: object) -> str:
    """A link to ``url`` that shows the address, which has been checked by ``_check_link``."""
    return (
        f'<link href="{html.escape(str(url), quote=True)}" color="{_LINK_TEXT.hexval()}">'
        f"{_plain(url)}</link>"
    )


_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


def _check_link(url: object, where: str) -> None:
    """A link is an http(s) address or a relative path; any other scheme (``file:``, ``javascript:``
    and the like) is refused. The role configs link to their own gap analysis by relative path."""
    text = str(url).strip()
    if _SCHEME_RE.match(text) and not text.lower().startswith(("http://", "https://")):
        raise ValueError(f"{where} {text!r} must be an http(s) address or a relative path")


# ── Card builder ────────────────────────────────────────────────────────────
class _CheckBox(Flowable):
    """A small printed tick box. ``checked`` draws a green check mark in it; an empty box is left to
    be ticked by pen."""

    def __init__(self, size: float, checked: bool = False):
        super().__init__()
        self.size = size
        self.checked = checked

    def wrap(self, availWidth, availHeight):
        return self.size, self.size

    def draw(self):
        c = self.canv
        c.setStrokeColor(_NOTE_TEXT)
        c.setLineWidth(0.8)
        c.rect(0, 0, self.size, self.size, stroke=1, fill=0)
        if self.checked:
            # A drawn path, not a font glyph, so it looks the same in every PDF viewer.
            n = self.size
            c.setStrokeColor(PALETTE["GREEN"])
            c.setLineWidth(max(1.2, n * 0.16))
            c.setLineCap(1)
            c.setLineJoin(1)
            path = c.beginPath()
            path.moveTo(n * 0.2, n * 0.52)
            path.lineTo(n * 0.42, n * 0.28)
            path.lineTo(n * 0.82, n * 0.76)
            c.drawPath(path, stroke=1, fill=0)


def _course_card(
    num, source, colour, title, url, gap, hrs, W, compact=False, height=None, checked=False
):
    """One course card ``W`` points wide. ``compact`` is the smaller version used in the
    two-column "Recently Completed" section. ``height`` makes the card exactly that tall, so the two
    cards of a row line up. Every card has a tick box in its top-right corner, with a check mark in
    it when ``checked`` (the item is completed)."""
    title_st, link_st, note_st = (
        (cbody_s, clink_s, cnote_s) if compact else (body_s, link_s, note_s)
    )
    badge_w = 0.7 * inch if compact else 0.95 * inch
    gutter = 0.05 * inch
    edge = 4 if compact else 6
    box_size = 7 if compact else 9
    box_col = box_size + 2 * edge
    heading = f"{_plain(num)}. " if str(num).strip() else ""
    inner = Table(
        [
            [Paragraph(f"<b>{heading}{_text(title)}</b>", title_st)],
            [Paragraph(_link(url), link_st)],
            [Paragraph(f"Closes: {_text(gap)}", note_st)],
            [Paragraph(f"Est: {_text(hrs)}", note_st)],
        ],
        colWidths=[W - badge_w - 0.1 * inch - gutter - box_col],
    )
    pad = 0.5 if compact else 1
    inner.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), pad),
                ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
            ]
        )
    )
    badge_tbl = Table(
        [[Paragraph(_text(source), _badge(num, colour, 7 if compact else 8))]],
        colWidths=[badge_w],
    )
    badge_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALETTE["LGRAY"]),
                ("ROWPADDING", (0, 0), (-1, -1), 3 if compact else 4),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    row = Table(
        [[badge_tbl, inner, _CheckBox(box_size, checked)]],
        colWidths=[badge_w + gutter, W - badge_w - gutter - box_col, box_col],
        rowHeights=[height] if height else None,
    )
    vert = 4 if compact else 7
    row.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALETTE["WHITE"]),
                ("BOX", (0, 0), (-1, -1), 0.5, PALETTE["MGRAY"]),
                ("LEFTPADDING", (0, 0), (-1, -1), edge),
                ("RIGHTPADDING", (0, 0), (-1, -1), edge),
                ("TOPPADDING", (0, 0), (-1, -1), vert),
                ("BOTTOMPADDING", (0, 0), (-1, -1), vert),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEABOVE", (0, 0), (-1, 0), 1, colour),
            ]
        )
    )
    return row


def _is_completed_heading(item: dict) -> bool:
    """The "RECENTLY COMPLETED ..." heading starts the section that is set in two compact
    columns, after the Key Links."""
    return item.get("type") == "head" and str(item.get("heading", "")).lstrip().upper().startswith(
        "RECENTLY COMPLETED"
    )


def _two_column_cards(items: list[dict], W: float) -> Table:
    """Compact cards in two columns, filled left to right and then down, so the order of the
    config is the reading order."""
    gap = 0.15 * inch
    col_w = (W - gap) / 2

    def card(it: dict, height: float | None = None) -> Table:
        return _course_card(
            it["num"],
            it["source"],
            _c(it["color"]),
            it["title"],
            it["url"],
            it["gap"],
            it["hrs"],
            col_w,
            compact=True,
            height=height,
            checked=True,
        )

    cards: list = []
    for i in range(0, len(items), 2):
        pair = items[i : i + 2]
        tallest = max(card(it).wrap(col_w, 10_000)[1] for it in pair)
        cards.extend(card(it, tallest) for it in pair)
    rows = [cards[i : i + 2] for i in range(0, len(cards), 2)]
    if len(rows[-1]) == 1:
        rows[-1].append("")
    grid = Table(rows, colWidths=[col_w, gap + col_w])
    grid.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (0, -1), 0),
                ("RIGHTPADDING", (0, 0), (0, -1), 0),
                ("LEFTPADDING", (1, 0), (1, -1), gap),
                ("RIGHTPADDING", (1, 0), (1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return grid


# ── Document assembly ───────────────────────────────────────────────────────
def _build(cfg: dict) -> Path:
    # Resolved by the same function the MCP server checks the path with, so the file is written
    # where the check looked.
    output = resolve_output_path(cfg["output"])
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"ERROR: cannot create output directory {output.parent}: {exc}", file=sys.stderr)
        raise

    doc = SimpleDocTemplate(
        str(output),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )
    W = letter[0] - 1.3 * inch
    story: list = []

    # Banner
    banner_cfg = cfg["banner"]
    banner = Table(
        [
            [Paragraph(_text(banner_cfg["title"]), title_s)],
            [Paragraph(_text(banner_cfg["subtitle"]), sub_s)],
            [Paragraph(_text(banner_cfg["meta"]), sub_s)],
        ],
        colWidths=[W],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALETTE["NAVY"]),
                ("TOPPADDING", (0, 0), (-1, 0), 16),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                ("TOPPADDING", (0, 1), (-1, 1), 4),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 4),
                ("TOPPADDING", (0, 2), (-1, 2), 4),
                ("BOTTOMPADDING", (0, 2), (-1, -1), 16),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 16))

    # Urgency (optional)
    _URGENCY_BG = colors.HexColor("#FEF2F2")
    urgency = cfg.get("urgency_text")
    if urgency:
        warn = Table([[Paragraph(f"<b>URGENT — </b>{_text(urgency)}", warn_s)]], colWidths=[W])
        warn.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), _URGENCY_BG),
                    ("BOX", (0, 0), (-1, -1), 1, PALETTE["RED"]),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(warn)
        story.append(Spacer(1, 8))

    # Legend
    legend_entries = cfg.get("legend", [])
    if legend_entries:
        leg_cells = [
            Paragraph(f"<b>{_text(e['label'])}</b>", _badge(f"l{i}", _c(e["color"])))
            for i, e in enumerate(legend_entries)
        ]
        leg = Table([leg_cells], colWidths=[W / len(legend_entries)] * len(legend_entries))
        leg.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), PALETTE["LGRAY"]),
                    ("ROWPADDING", (0, 0), (-1, -1), 7),
                    ("GRID", (0, 0), (-1, -1), 0.4, PALETTE["MGRAY"]),
                ]
            )
        )
        story.append(leg)
        story.append(Spacer(1, 10))

    # About
    story.append(Paragraph("About This Plan", sec_s))
    story.append(HRFlowable(width=W, thickness=1, color=PALETTE["MGRAY"], spaceAfter=5))
    about = cfg["about_text"]
    if isinstance(about, str):
        story.append(Paragraph(_text(about), body_s))
    else:  # a list of short points, one bullet each
        for point in about:
            story.append(Paragraph(_text(point), about_bullet_s, bulletText="•"))
    story.append(Spacer(1, 10))

    # Plan
    story.append(Paragraph("Course + Applied Skills Details", sec_s))
    story.append(HRFlowable(width=W, thickness=1, color=PALETTE["MGRAY"], spaceAfter=6))
    plan = cfg["plan"]
    split = next((i for i, it in enumerate(plan) if _is_completed_heading(it)), len(plan))
    main_plan, completed_plan = plan[:split], plan[split:]
    for item in main_plan:
        kind = item.get("type", "course")
        if kind == "head":
            colour = _c(item["color"])
            story.append(Spacer(1, 6))
            story.append(Paragraph(_text(item["heading"]), ssec_s))
            story.append(HRFlowable(width=W, thickness=0.5, color=PALETTE["MGRAY"], spaceAfter=4))
        else:
            colour = _c(item["color"])
            story.append(
                _course_card(
                    item["num"],
                    item["source"],
                    colour,
                    item["title"],
                    item["url"],
                    item["gap"],
                    item["hrs"],
                    W,
                )
            )
            story.append(Spacer(1, 5))

    # Key Links
    story.append(PageBreak())
    story.append(Paragraph("Key Links", sec_s))
    story.append(HRFlowable(width=W, thickness=1, color=PALETTE["MGRAY"], spaceAfter=6))
    for entry in cfg.get("key_links", []):
        story.append(
            Paragraph(
                f"<b>{_text(entry['label'])}:</b> {_link(entry['url'])}",
                body_s,
            )
        )
        story.append(Spacer(1, 3))

    # Recently Completed: after the Key Links, behind a heavier rule, in two compact columns
    if completed_plan:
        story.append(Spacer(1, 12))
        story.append(HRFlowable(width=W, thickness=2.5, color=PALETTE["BLUE"], spaceAfter=4))
        story.append(Paragraph(_text(completed_plan[0]["heading"]), ssec_s))
        story.append(HRFlowable(width=W, thickness=0.5, color=PALETTE["MGRAY"], spaceAfter=4))
        done = [it for it in completed_plan[1:] if it.get("type", "course") == "course"]
        if done:
            story.append(_two_column_cards(done, W))

    # Footer
    story.append(Spacer(1, 14))
    story.append(HRFlowable(width=W, thickness=0.5, color=PALETTE["MGRAY"], spaceAfter=5))
    story.append(Paragraph(_text(cfg["footer"]), note_s))

    doc.build(story)
    return output


# ── Config loader & CLI ─────────────────────────────────────────────────────
def load_config(path: Path) -> dict[str, Any]:
    """Validate the role JSON before handing it to the engine."""
    cfg: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))

    for key in ("output", "banner", "about_text", "plan", "footer"):
        if key not in cfg:
            raise ValueError(f"Config missing required key: '{key}'")

    about = cfg["about_text"]
    if not isinstance(about, str) and not (
        isinstance(about, list) and about and all(isinstance(point, str) for point in about)
    ):
        raise ValueError("'about_text' must be a string or a non-empty list of strings")

    for key in ("title", "subtitle", "meta"):
        if key not in cfg["banner"]:
            raise ValueError(f"banner.{key} missing")

    if not isinstance(cfg["plan"], list) or not cfg["plan"]:
        raise ValueError("'plan' must be a non-empty list")

    for i, item in enumerate(cfg["plan"]):
        kind = item.get("type")
        if kind not in ("head", "course"):
            raise ValueError(f"plan[{i}] has invalid 'type' {kind!r}; expected 'head' or 'course'")
        if kind == "head":
            for key in ("color", "heading"):
                if key not in item:
                    raise ValueError(f"plan[{i}] (head) missing '{key}'")
        else:
            for key in ("source", "color", "num", "title", "url", "gap", "hrs"):
                if key not in item:
                    raise ValueError(f"plan[{i}] (course) missing '{key}'")

    for key in ("legend", "key_links"):
        if key in cfg and not isinstance(cfg[key], list):
            raise ValueError(f"'{key}' must be a list")

    for i, item in enumerate(cfg["plan"]):
        if item.get("type") == "course":
            _check_link(item["url"], f"plan[{i}].url")
    for i, entry in enumerate(cfg.get("key_links", [])):
        _check_link(entry["url"], f"key_links[{i}].url")

    return cfg


def render_config_file(cfg_path: Path) -> Path:
    """Render the learning plan described by the role JSON at ``cfg_path`` and return the PDF path.

    Raises ``FileNotFoundError`` if the file is missing, and ``ValueError`` (``json.JSONDecodeError``
    for bad JSON) if the config is not valid.
    """
    if not cfg_path.exists():
        raise FileNotFoundError(f"config file not found: {cfg_path}")
    try:
        cfg = load_config(cfg_path)
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON parse error in {cfg_path}: {exc}") from exc
    return _build(cfg)


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    parser = argparse.ArgumentParser(
        prog="jobo generate-learning-plan",
        description="Render a role-specific Learning Plan PDF from JSON.",
    )
    parser.add_argument(
        "role_json", help="Path to role JSON config (see templates/roles/_example.json)"
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    try:
        out = render_config_file(Path(args.role_json))
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
