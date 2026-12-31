"""Local-only ingestion. Provider adapters deliberately have no role here."""

import csv
import io
import json
import re
from datetime import datetime, timezone
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class Upload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    format: Literal["csv", "json"]
    content: str = Field(min_length=1, max_length=100000)


class Row(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: str | int | None = None
    timestamp: datetime
    service: str = Field(pattern=r"^[A-Za-z0-9_.:-]{1,64}$")
    severity: Literal["info", "warning", "error", "critical", "unknown"]
    kind: Literal["log", "alert", "metric", "deploy", "runbook"]
    message: str = Field(min_length=1, max_length=800)

    @field_validator("timestamp", mode="before")
    @classmethod
    def utc(cls, value):
        if not isinstance(value, str) or not re.fullmatch(
            r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:[0-5]\d)", value
        ):
            raise ValueError("Expected ISO timestamp with offset")
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(
            timezone.utc
        )


def unique_fields(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError
    return dict(pairs)


def normalize(body):
    text = body.content.removeprefix("\ufeff")
    try:
        if body.format == "csv":
            reader = csv.reader(io.StringIO(text, newline=""), strict=True)
            header = next(reader)
            if set(header) not in (
                set(Row.model_fields),
                set(Row.model_fields) - {"id"},
            ) or len(header) != len(set(header)):
                raise HTTPException(
                    422,
                    "Expected timestamp, service, kind, severity, message and optional id.",
                )
            rows = [dict(zip(header, r, strict=True)) for r in reader]
        else:
            rows = json.loads(text, object_pairs_hook=unique_fields)
            if isinstance(rows, dict) and set(rows) == {"events"}:
                rows = rows["events"]
        if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
            raise HTTPException(
                422, "Provide 1–100 events as an array, events object or CSV."
            )
        parsed = []
        for i, row in enumerate(rows, 1):
            try:
                event = Row.model_validate(row)
                event.message.encode("utf-8")
                parsed.append(event)
            except ValidationError as exc:
                field = exc.errors()[0]["loc"]
                name = (
                    field[0]
                    if field and field[0] in Row.model_fields
                    else "row or extra field"
                )
                raise HTTPException(
                    422, f"Row {i}: invalid {name}. Check the example and limits."
                ) from None
    except (ValueError, OverflowError, RecursionError, csv.Error, StopIteration):
        raise HTTPException(
            422, "Malformed input. Check JSON syntax or CSV column counts."
        ) from None
    parsed.sort(key=lambda e: e.timestamp)
    return [
        dict(e.model_dump(mode="json"), id=f"E{i:02}") for i, e in enumerate(parsed, 1)
    ]


# Each rule needs a symptom and either a nearby change or corroborating symptom.
# For capacity, require BOTH utilization and delay in the same window.
RULES = [
    (
        "Authentication or certificate failure",
        r"tls|x509|certificate|auth(?:entication)?|unauthorized|\b401\b",
        r"login|auth|certificate|tls",
        "Compare certificate chains and login traces across replicas. Matching successful handshakes weaken this explanation.",
    ),
    (
        "DNS or connection failure",
        r"dns|enotfound|econnrefused|connection refused|name resolution",
        r"dns|connection|lookup",
        "Compare endpoint settings and DNS results on affected hosts. Consistent resolution weakens the DNS explanation.",
    ),
    (
        "Worker saturation",
        r"saturat|all .*occupied|100%|high cpu|pool exhausted",
        r"utilization|capacity|queue|cpu",
        "Inspect queue depth and available slots. Idle workers during the delay weaken saturation.",
    ),
    (
        "Regression after a change",
        r"http 5\d\d|exception|crash|timeout|\b5\d\d errors",
        r"requests|health|http",
        "Compare failure rates by version. Similar rates before the release weaken a regression.",
    ),
]


def rank(events):
    candidates = []
    for service in sorted({e["service"] for e in events}):
        stream = [
            (datetime.fromisoformat(e["timestamp"]), e, e["message"].lower())
            for e in events
            if e["service"] == service and e["kind"] != "runbook"
        ]
        for title, pattern, health, check in RULES:
            best = None
            for time, event, msg in stream:
                if (
                    event["severity"] not in ("warning", "error", "critical")
                    or not re.search(pattern, msg)
                    or event["kind"] == "deploy"
                ):
                    continue
                support = []
                against = []
                changed = None
                delay = False
                for stamp, row, text in stream:
                    delta = (stamp - time).total_seconds()
                    if abs(delta) > 300:
                        continue
                    if row["kind"] == "deploy" and delta <= 0:
                        changed = row["id"]
                    elif (
                        row["severity"] == "info"
                        and re.search(health, text)
                        and re.search(
                            r"\b(healthy|passed|normal|successful|ok|idle)\b", text
                        )
                    ):
                        against.append(row["id"])
                    elif row["kind"] != "deploy" and row["severity"] in (
                        "warning",
                        "error",
                        "critical",
                    ):
                        delayed = title == "Worker saturation" and re.search(
                            r"latency|delay|backlog|queue grew", text
                        )
                        if delayed and row != event:
                            delay = row["id"]
                        if delayed or re.search(pattern, text):
                            support.append(row["id"])
                # Count only the nearest preceding release, even during deploy churn.
                if changed:
                    support.append(changed)
                if (
                    len(support) < 2
                    or (title == "Worker saturation" and not delay)
                    or (title == "Regression after a change" and not changed)
                ):
                    continue
                # Preserve the trigger, change and paired delay under the citation cap.
                required = [x for x in (event["id"], changed, delay) if x]
                selected = list(dict.fromkeys(required + support))[:8]
                cited = [row["id"] for _, row, _ in stream if row["id"] in selected]
                score = len(cited) - len(against)
                if best is None or score > best[0]:
                    best = (
                        score,
                        dict(
                            title=f"{service} · {title}",
                            supporting_event_ids=cited,
                            contradicting_event_ids=against[:8],
                            missing_evidence=check,
                            source_ids=[],
                        ),
                    )
            if best:
                candidates.append(best)
    return [item for score, item in sorted(candidates, key=lambda pair: -pair[0])[:3]]
