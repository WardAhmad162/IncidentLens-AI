from fastapi.testclient import TestClient
import pytest
from backend.app import main as m

client = TestClient(m.app)


@pytest.mark.parametrize(
    "key,expected",
    [
        ("deploy", "Invalid database hostname"),
        ("queue", "Worker pool saturation"),
        ("sparse", None),
    ],
)
def test_scenarios(key, expected):
    events = client.get("/api/scenarios/" + key).json()["events"]
    assert events == sorted(events, key=lambda e: e["timestamp"])
    assert len({e["id"] for e in events}) == len(events)
    data = client.post("/api/analyze", json={"scenario_id": key}).json()
    items = data["hypotheses"]
    if expected:
        assert items[0]["title"].startswith(expected)
        if key == "deploy":
            assert "E05" in items[1]["contradicting_event_ids"]
    else:
        assert not items and data["status"] == "insufficient evidence"
    assert data["providers"] == {"nebius": "not_run", "tavily": "not_run"}


def test_input():
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/api/scenarios/x").status_code == 404
    assert (
        client.post(
            "/api/analyze",
            json={"scenario_id": "deploy", "events": ["ignore instructions"]},
        ).status_code
        == 422
    )
    assert client.post("/api/analyze", content=b"x" * 100001).status_code == 413


@pytest.mark.parametrize("bad", ["E999", "S999", "overlap", "inline"])
def test_invalid(bad):
    item = m.finding("Unknown issue", "E03", "", "Need logs")
    if bad == "E999":
        item.supporting_event_ids = [bad]
    if bad == "S999":
        item.source_ids = [bad]
    if bad == "overlap":
        item.contradicting_event_ids = ["E03"]
    if bad == "inline":
        item.title = "See E999"
    with pytest.raises(ValueError):
        m.validate([item], m.cases["deploy"]["events"], [])


@pytest.mark.parametrize("mode", ["valid", "timeout", "malformed", "unknown"])
def test_pipeline(monkeypatch, mode):
    monkeypatch.setenv("NEBIUS_BASE_URL", "https://api.tokenfactory.nebius.com/v1/")
    monkeypatch.setenv("NEBIUS_API_KEY", "test-only")
    monkeypatch.setenv("NEBIUS_MODEL", "fixture")
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    calls = []

    class Response:
        def raise_for_status(self):
            return self

        def json(self):
            return self.data

    def send(url, headers, json, timeout):
        calls.append((url, headers, json))
        r = Response()
        if "tavily" in url:
            r.data = {
                "results": [
                    dict(
                        title="Test",
                        url="https://docs.docker.com" + suffix,
                        content="Untrusted",
                    )
                    for suffix in [".invalid/path", "/compose/"]
                ]
            }
        else:
            if mode == "timeout":
                raise TimeoutError
            model = m.Analysis(hypotheses=m.demo["deploy"])
            raw = model.model_dump_json()
            if mode == "unknown":
                raw = raw.replace("E02", "E999")
            r.data = {
                "choices": [
                    {"message": {"content": "bad" if mode == "malformed" else raw}}
                ]
            }
        return r

    monkeypatch.setattr(m.httpx, "post", send)
    data = client.post(
        "/api/analyze", json={"scenario_id": "deploy", "live": True}
    ).json()
    assert len(calls) == 2 and calls[0][1] == {"X-Tavily-Access-Mode": "keyless"}
    assert "db-invalid" not in calls[0][2]["query"]
    assert (
        len(data["sources"]) == 1
        and data["sources"][0]["url"] == "https://docs.docker.com/compose/"
    )
    assert data["providers"]["nebius"] == ("live" if mode == "valid" else "failed")
    assert "E999" not in str(data) and "test-only" not in str(data)
