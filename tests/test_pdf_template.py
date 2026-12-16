"""Stdlib smoke tests for jobomatic.documents.adapters.pdf_template."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from jobomatic.documents.adapters import pdf_template

pdf_template_main = pdf_template.main


class PdfTemplateSmokeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="pdf-template-smoke-"))
        self.example = Path(__file__).resolve().parents[1] / "templates" / "roles" / "_example.json"
        self.assertTrue(self.example.exists(), "roles/_example.json fixture missing")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _make_config(self) -> Path:
        cfg = json.loads(self.example.read_text(encoding="utf-8"))
        cfg["output"] = str(self.tmp / "smoke.pdf")
        cfg_path = self.tmp / "smoke.json"
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
        return cfg_path

    def test_builds_pdf_from_example_role(self) -> None:
        cfg_path = self._make_config()
        rc = pdf_template_main([str(cfg_path)])
        self.assertEqual(rc, 0)
        out = Path(cfg_path).parent / "smoke.pdf"
        self.assertTrue(out.exists(), "PDF output file was not created")
        self.assertGreater(out.stat().st_size, 0, "PDF output file is empty")

    def test_missing_config_file_returns_nonzero(self) -> None:
        rc = pdf_template_main([str(self.tmp / "does-not-exist.json")])
        self.assertEqual(rc, 1)

    def test_invalid_json_returns_nonzero(self) -> None:
        bad_path = self.tmp / "bad.json"
        bad_path.write_text("not json", encoding="utf-8")
        rc = pdf_template_main([str(bad_path)])
        self.assertEqual(rc, 1)

    def test_empty_plan_returns_nonzero(self) -> None:
        cfg = json.loads(self.example.read_text(encoding="utf-8"))
        cfg["output"] = str(self.tmp / "empty-plan.pdf")
        cfg["plan"] = []
        cfg_path = self.tmp / "empty-plan.json"
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
        rc = pdf_template_main([str(cfg_path)])
        self.assertEqual(rc, 1)

    def test_recently_completed_follows_key_links_in_two_columns(self) -> None:
        cfg = json.loads(self.example.read_text(encoding="utf-8"))
        cfg["output"] = str(self.tmp / "completed.pdf")
        card = {
            "type": "course",
            "source": "Pluralsight",
            "color": "GREEN",
            "num": "",
            "title": "Done course",
            "url": "https://example.com/c",
            "gap": "Closes it.",
            "hrs": "1h",
        }
        cfg["plan"] = cfg["plan"] + [
            {
                "type": "head",
                "color": "BLUE",
                "heading": "RECENTLY COMPLETED + CORRECTIONS (3 items)",
            },
            card,
            card,
            card,  # an odd count leaves one empty cell
        ]
        cfg["key_links"] = [{"label": "Link", "url": "https://example.com"}]
        cfg_path = self.tmp / "completed.json"
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
        self.assertEqual(pdf_template_main([str(cfg_path)]), 0)

        story_items = cfg["plan"]
        split = next(
            i for i, it in enumerate(story_items) if pdf_template._is_completed_heading(it)
        )
        self.assertEqual(story_items[split]["heading"][:8], "RECENTLY")
        grid = pdf_template._two_column_cards(story_items[split + 1 :], 500.0)
        self.assertEqual(len(grid._cellvalues), 2)  # 3 cards -> 2 rows of 2 cells
        self.assertEqual(grid._cellvalues[1][1], "")

    def test_every_card_has_a_tick_box_and_completed_ones_are_checked(self) -> None:
        item = {
            "num": "1",
            "source": "Pluralsight",
            "color": "GREEN",
            "title": "T",
            "url": "https://example.com",
            "gap": "g",
            "hrs": "1h",
        }
        for checked in (False, True):
            card = pdf_template._course_card(
                *[item[k] for k in ("num", "source")],
                pdf_template._c("GREEN"),
                *[item[k] for k in ("title", "url", "gap", "hrs")],
                400.0,
                checked=checked,
            )
            boxes = [c for c in card._cellvalues[0] if isinstance(c, pdf_template._CheckBox)]
            self.assertEqual(len(boxes), 1)
            self.assertEqual(boxes[0].checked, checked)
        grid = pdf_template._two_column_cards([{**item, "num": ""}], 500.0)
        completed_card = grid._cellvalues[0][0]
        self.assertTrue(completed_card._cellvalues[0][2].checked)

    def test_about_text_may_be_a_list_of_bullets(self) -> None:
        cfg = json.loads(self.example.read_text(encoding="utf-8"))
        cfg["output"] = str(self.tmp / "bullets.pdf")
        cfg["about_text"] = ["First point.", "Second point."]
        cfg_path = self.tmp / "bullets.json"
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
        self.assertEqual(pdf_template_main([str(cfg_path)]), 0)
        self.assertTrue((self.tmp / "bullets.pdf").exists())

        for bad in ([], [1], 5):
            cfg["about_text"] = bad
            cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
            self.assertEqual(pdf_template_main([str(cfg_path)]), 1, bad)

    def test_other_headings_are_not_the_completed_section(self) -> None:
        self.assertFalse(pdf_template._is_completed_heading({"type": "head", "heading": "PHASE 1"}))
        self.assertFalse(
            pdf_template._is_completed_heading({"type": "course", "heading": "RECENTLY"})
        )


if __name__ == "__main__":
    unittest.main()
