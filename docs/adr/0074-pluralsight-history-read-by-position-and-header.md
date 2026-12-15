# 0074 — The Pluralsight history page is read by position and header, and the web page reads a pasted table

**Status:** Accepted. Built. Amends [0025](0025-simple-web-ui.md) (the web page now reads a pasted
table). Applies [0007](0007-fail-loud-on-malformed-input.md).

## Context

In December 2026 Pluralsight changed the markup of its course-history page. `learning import` and the
web Pluralsight page then refused the new export:

```
no <tr role='row'> elements: the table structure is missing
only 0 rows with 8+ gridcell columns (expected 10+)
```

That was the check from ADR 0007 working: the reader found rows and cells through `role="row"` and
`role="gridcell"`, and the new page has neither. Nothing was imported wrongly. The standalone page
(`templates/pluralsight_import_template.html`) used the same two selectors, so it stopped working too.

What changed, from a saved copy of the new page (300 rows):

| | Before | Now |
|---|---|---|
| Rows | `<tr role="row">` | `<tr class="…">`, no `role` anywhere |
| Cells | `<td role="gridcell">`, 8 | plain `<td>`, 9 (a last, empty Actions cell) |
| Header | not used | `<thead>` of `<th scope="col">`; three header texts carry leaked build text (`// @ts-expect-error …`) after the name |
| Columns used | title 1, type 2, duration 5, completion % 6, date 7 | the same positions |
| Type, date | `<span>Course</span>`, `<time datetime="MM-DD-YYYY">` | unchanged |

So only the way rows and cells are found changed, not what the columns mean. The stored data and the
import-file format are not affected.

[ADR 0025](0025-simple-web-ui.md) kept a pasted table out of the web page: the standalone page was the
only place that read one, because its script cannot run under the web UI's content policy (no inline
script). The person using the tool now wants the steps for making an import from a history table on the
web page itself.

## Decision

1. **Rows are the `<tr>` elements with eight or more `<td>`, and cells are read by position.** No
   `role` attribute is needed. A saved page in the earlier markup still reads.
2. **When the page has a header row, each column the reader uses is checked against it.** The check
   compares the start of each header text (Title, Type, Duration, Completion, Last Viewed), because of
   the leaked text after the name. A moved or renamed column stops the import and names the column
   and what the page calls it. With no header row the reader falls back to position and the earlier
   checks (ten or more rows, a Course or Lab span, a `MM-DD-YYYY` time).
3. **The date is the page's Last Viewed column.** It is saved as the completion date, as before. The
   preview says so on every import that saves a date, because a course opened again later can show a
   later date than the day it was finished. A better source for the completion date is not part of
   this decision.
4. **The web Pluralsight page reads a pasted table through the same command and reader.** It has a
   labelled paste box beside a step-by-step list; the details come first and the file choice below.
   A chosen file wins over pasted text. The page has no parser and no script of its own.
5. **The paste box is a plain (URL-encoded) form.** Werkzeug limits one multipart field to 500 kB
   and a whole history table is larger; a plain form has no such limit. The 2 MiB cap on a request
   stays, as for the MCP import tool.
6. **The standalone page and the reader share the header list.** `HEADER_PREFIXES` is in both, and a
   test fails if they differ, the same way it already holds `FORMAT` and `VERSION`.

## Consequences

- A saved history page in the new markup imports. A real export read in the command and in a browser
  gave the same count of completed items (249 of 300 rows).
- A future change that moves a column fails with the column named, instead of reading the wrong
  cell. A change in the markup that removes the table or its cells still fails as before.
- The web page and the command now read pasted or saved tables with one reader. The standalone page
  remains a second copy of the rules, for making an import file without the web UI. Its script cannot
  be run in the tests, so the parity test covers the constants and the absence of `role` selectors,
  and a person checks it in a browser after a markup change.
- A history over about 2 MiB is refused with a "Too large" page. Copying only the `<table>` element
  keeps it well under.
- Ids do not change. A dry run of the new export against the stored history gave 13 new, 3 changed
  (durations a minute off) and 0 re-keyed; the labs matched their stored ids.
- Test fixtures write the new markup, with the earlier markup kept in one builder. They are fictional:
  a real export is private and is not committed.
