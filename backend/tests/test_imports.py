import json
from pathlib import Path
import httpx
import pytest
from fastapi.testclient import TestClient
from backend.app import main as m

client = TestClient(m.app)
route = "/api/analyze/custom"
sample = Path("frontend/public/rotation.csv").read_text()
row = dict(
    id="E999",
    timestamp="2027-01-01T00:00:00Z",
    service="web",
    kind="log",
    severity="error",
    message="DNS lookup failed",
)


def post(events):
    return client.post(route, json=dict(format="json", content=json.dumps(events)))


def test_rotation(monkeypatch):
    monkeypatch.setattr(
        m.httpx, "post", lambda *a, **k: pytest.fail("data sent to provider")
    )
    data = dict(format="csv", content=sample)
    incident = client.post("/api/preview", json=data).json()
    report = client.post(route, json=data).json()
    assert incident == report["incident"]
    assert incident["events"][0]["timestamp"] == "2026-12-31T22:00:00Z"
    assert len(report["hypotheses"]) == 1
    item = report["hypotheses"][0]
    assert item["supporting_event_ids"] == ["E01", "E02", "E04"]
    assert item["contradicting_event_ids"] == ["E05"]
    assert report["mode"] == "Rule-based analysis"
    assert client.post(route, json=dict(data, live=True)).status_code == 422


@pytest.mark.parametrize(
    "bad",
    [
        [],
        [row] * 101,
        [dict(row, timestamp="2026-12-31")],
        [dict(row, kind="cmd")],
        [dict(row, severity="bogus")],
        [dict(row, message=" " * 2)],
        [row, dict(row, message="a" * 801)],
        [dict(row, service="")],
        [dict(row, extra=1)],
    ],
)
def test_invalid(bad):
    assert post(bad).status_code == 422


@pytest.mark.parametrize(
    "content",
    [
        "",
        sample + "missing,fields",
        sample + "a,b,c,d,e,f",
        sample.replace("service", "timestamp"),
    ],
)
def test_csv(content):
    assert (
        client.post(route, json=dict(format="csv", content=content)).status_code == 422
    )


@pytest.mark.parametrize(
    "other",
    [
        dict(row, service="other"),
        dict(row, timestamp="2027-01-01T00:05:01Z"),
        dict(row, kind="runbook"),
        dict(row, kind="deploy", timestamp="2027-01-01T00:00:01Z"),
    ],
)
def test_no_correlation(other):
    assert post([row, other]).json()["status"] == "insufficient evidence"


def test_abstain():
    assert not post([dict(row, message="unclassified warning")] * 3).json()[
        "hypotheses"
    ]


def test_ids_and_cap():
    events = [dict(row, service=str(i % 4)) for i in range(100)]
    report = post({"events": events}).json()
    assert len(report["hypotheses"]) == 3
    assert len({e["id"] for e in report["incident"]["events"]}) == 100
    assert report["incident"]["events"][0]["id"] == "E01"


def test_capacity():
    data = post(
        [dict(row, message="pool exhausted"), dict(row, message="latency rising")]
    ).json()
    assert "Worker saturation" in data["hypotheses"][0]["title"]


def test_regression():
    data = post([dict(row, kind="deploy"), dict(row, message="HTTP 503")]).json()
    assert "Regression" in data["hypotheses"][0]["title"]


def test_duplicate():
    with pytest.raises(ValueError):
        m.validate(
            [m.finding("test", "E01 E01", "", "more traces")], [dict(id="E01")], []
        )


@pytest.mark.parametrize("code", [403, 429])
def test_fallback(monkeypatch, code):
    monkeypatch.delenv("NEBIUS_API_KEY", raising=False)

    def fail(*args, **kwargs):
        return httpx.Response(
            code, request=httpx.Request("POST", "https://api.tavily.com/search")
        )

    monkeypatch.setattr(m.httpx, "post", fail)
    data = client.post(
        "/api/analyze", json=dict(scenario_id="deploy", live=True)
    ).json()
    assert data["providers"] == dict(nebius="not_configured", tavily="failed")
    assert str(code) in data["warnings"][0]
    assert data["mode"] == "Deterministic fixture demo" and not data["sources"]


def test_many_releases_do_not_inflate_confidence():
    events = [dict(row, kind="deploy")] * 10 + [row]
    item = post(events).json()["hypotheses"][0]
    assert item["supporting_event_ids"] == ["E10", "E11"]


def test_malformed_offset():
    assert post([dict(row, timestamp="2027-01-01T00:00:00+02:68")]).status_code == 422


def test_exclusion_recomputes_without_renumbering():
    data = dict(format="csv", content=sample)
    original = client.post(route, json=data).json()
    revised = client.post(route + "?exclude=E05", json=data).json()
    assert original["incident"] == revised["incident"]
    h = revised["hypotheses"][0]
    assert h["supporting_event_ids"] == ["E01", "E02", "E04"]
    assert h["contradicting_event_ids"] == []
    assert client.post(route, json=data).json()["hypotheses"] == original["hypotheses"]


def test_exclusion_can_force_abstention():
    data = dict(format="json", content=json.dumps([row, row]))
    assert client.post(route, json=data).json()["hypotheses"]
    assert (
        client.post(route + "?exclude=E01", json=data).json()["status"]
        == "insufficient evidence"
    )


def test_unknown_exclusions():
    assert (
        client.post(
            route + "?exclude=E99", json=dict(format="csv", content=sample)
        ).status_code
        == 422
    )
    assert (
        client.get("/api/scenarios/deploy/sensitivity?exclude=E99").status_code == 422
    )


def test_fixture_original_unchanged():
    response = client.get("/api/scenarios/deploy/sensitivity?exclude=E03").json()
    assert len(response["hypotheses"]) == 1
    assert "E03" not in str(response["hypotheses"])
    assert (
        len(m.demo["deploy"]) == 2 and "E03" in m.demo["deploy"][0].supporting_event_ids
    )


def test_exclusion_reorders_competing_services():
    events = [row, row, dict(row, service="worker"), dict(row, service="worker")]
    data = dict(format="json", content=json.dumps(events))
    assert (
        client.post(route, json=data).json()["hypotheses"][0]["title"].startswith("web")
    )
    revised = client.post(route + "?exclude=E01", json=data).json()
    assert revised["hypotheses"][0]["title"].startswith("worker")
