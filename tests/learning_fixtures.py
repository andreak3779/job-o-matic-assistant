"""Fictional Pluralsight pages and Microsoft Learn transcripts for the learning tests."""

from __future__ import annotations

import datetime as dt
from typing import Any

from jobomatic.learning.model import Kind, LearningItem, Provider, SummarySource

# The header texts of Pluralsight's history table, with the build text its page leaks after three
# of them. Fictional courses and dates only: a real export is private and is never a fixture.
_LEAK = (
    " // @ts-expect-error TS(17004): Cannot use JSX unless the '--jsx' flag is provided..."
    " Remove this comment to see the full error message"
)
NEW_HEADERS = [
    "Achievement",
    "Title" + _LEAK,
    "Type",
    "View Time",
    "Progress",
    "Duration" + _LEAK,
    "Completion %" + _LEAK,
    "Last Viewed" + _LEAK,
    "Actions",
]


def row(
    title: str,
    *,
    entry_type: str = "Course",
    duration: str = "1h 30m",
    percent: str = "100.0%",
    when: str | None = "08-15-2026",
    href: str | None = None,
) -> str:
    """One row of the history table as Pluralsight writes it now: no role attributes, 9 cells."""
    href = href or f"/library/courses/{title.lower().replace(' ', '-')}"
    date_cell = f'<time datetime="{when}">{when}</time>' if when else "-"
    return (
        '<tr class="pd-row x1">'
        '<td class="a"></td>'
        f'<td class="b"><a href="{href}">{title}</a></td>'
        f'<td class="c"><a href="/course-player?clipId=1"><span>{entry_type}</span></a></td>'
        '<td><time datetime="PT4200S">1h 10m</time></td>'
        '<td><time datetime="PT3000S">50m</time></td>'
        f'<td><time datetime="PT5400S">{duration}</time></td>'
        f"<td>{percent}</td>"
        f"<td>{date_cell}</td>"
        "<td></td>"
        "</tr>"
    )


def page(rows: list[str], *, headers: list[str] | None = None) -> str:
    """A history page of at least ten rows, with its header row. ``headers=[]`` leaves it out."""
    filler = [row(f"Filler course {n}") for n in range(max(0, 10 - len(rows)))]
    texts = NEW_HEADERS if headers is None else headers
    head = (
        "<thead><tr>" + "".join(f'<th scope="col">{t}</th>' for t in texts) + "</tr></thead>"
        if texts
        else ""
    )
    return f"<html><body><table>{head}<tbody>{''.join(rows + filler)}</tbody></table></body></html>"


def old_row(
    title: str,
    *,
    entry_type: str = "Course",
    duration: str = "1h 30m",
    percent: str = "100.0%",
    when: str | None = "08-15-2026",
    href: str | None = None,
) -> str:
    """One row as Pluralsight wrote it before December 2026: role attributes, 8 cells."""
    href = href or f"/library/courses/{title.lower().replace(' ', '-')}"
    date_cell = f'<time datetime="{when}">{when}</time>' if when else "-"
    return (
        '<tr role="row">'
        '<td role="gridcell"></td>'
        f'<td role="gridcell"><a href="{href}">{title}</a></td>'
        f'<td role="gridcell"><span>{entry_type}</span></td>'
        '<td role="gridcell"><time>1h 10m</time></td>'
        '<td role="gridcell">-</td>'
        f'<td role="gridcell">{duration}</td>'
        f'<td role="gridcell">{percent}</td>'
        f'<td role="gridcell">{date_cell}</td>'
        "</tr>"
    )


def old_page(rows: list[str]) -> str:
    filler = [old_row(f"Filler course {n}") for n in range(max(0, 10 - len(rows)))]
    return f"<html><body><table>{''.join(rows + filler)}</table></body></html>"


def item(
    slug: str,
    *,
    title: str | None = None,
    provider: Provider = Provider.PLURALSIGHT,
    kind: Kind = Kind.COURSE,
    minutes: int | None = 90,
    topics: list[str] | None = None,
    summary: str | None = None,
    summary_source: SummarySource | None = None,
    completed: dt.date | None = dt.date(2026, 8, 15),
) -> LearningItem:
    return LearningItem(
        id=f"{provider.value}:{slug}",
        provider=provider,
        kind=kind,
        title=title or slug.replace("-", " ").title(),
        url=f"https://example.com/{slug}",
        completed_on=completed,
        duration_minutes=minutes,
        topics=topics or [],
        summary=summary,
        summary_source=summary_source,
        source="test",
    )


def transcript(modules: int = 2, paths: int = 1, **extra: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "userName": "Sarah Ashford",
        "contactEmail": "sarah.ashford.dev@example.com",
        "totalModulesCompleted": modules,
        "totalLearningPathsCompleted": paths,
        "totalTrainingMinutes": 30 * modules,
        "modulesCompleted": [
            {
                "uid": f"learn.example.module-{n}",
                "title": f"Example module {n}",
                "description": "Learn how to&nbsp;do a thing  with   care.",
                "durationInMinutes": 30,
                "completedOn": "2026-04-20T17:15:35.4810887+00:00",
                "url": f"/training/modules/module-{n}/",
            }
            for n in range(modules)
        ],
        "learningPathsCompleted": [
            {
                "uid": f"learn.example.path-{n}",
                "title": f"Example path {n}",
                "description": "A path.",
                "durationInMinutes": 30 * modules,
                "completedOn": "2026-05-01T10:00:00+00:00",
            }
            for n in range(paths)
        ],
        "certificationData": {
            "activeCertifications": [
                {
                    "name": "Example Certified: Fundamentals",
                    "dateEarned": "2026-04-18T15:49:03+00:00",
                }
            ],
            "passedExams": [
                {
                    "examTitle": "Example Fundamentals",
                    "examNumber": "EX-100",
                    "examDateTaken": "2026-04-18T15:49:03+00:00",
                }
            ],
        },
        "appliedSkillsData": {
            "appliedSkillsCredentials": [
                {"title": "Applied Skills: Do the thing", "awardedOn": "2026-04-20T17:57:33+00:00"}
            ]
        },
    }
    data.update(extra)
    return data
