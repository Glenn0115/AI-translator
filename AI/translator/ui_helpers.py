from __future__ import annotations

from typing import Any


def metric_rows(evaluation: dict[str, Any]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for metric in evaluation.get("metrics", []):
        score = round(float(metric.get("score", 0)) * 100)
        rows.append(
            {
                "metric": str(metric.get("label", metric.get("key", ""))),
                "score": f"{score}%",
                "rationale": str(metric.get("rationale", "")),
            }
        )
    return rows


def adaptation_rows(evaluation: dict[str, Any]) -> list[dict[str, str | int]]:
    return [
        {"item": index, "note": str(note)}
        for index, note in enumerate(evaluation.get("adaptation_notes", []), start=1)
    ]
