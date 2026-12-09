"""Deterministic Copilot evidence-quality checks. All records are fixtures."""
import json
from datetime import datetime, timezone

from novarithm.copilot.market import series_url
from novarithm.copilot.reasoning import assess

CLOCK = datetime(2026, 12, 9, tzinfo=timezone.utc)
ITEM = {"item_id": "FIXTURE-012", "is_complete": "1", "shop_main_cate": "Shoes"}
SERIES = "CUUR0000SEAE"
MARKET = {"source": "BLS via FRED", "url": series_url(SERIES), "query": SERIES,
          "category": "Shoes", "market": "US", "event_date": "2026-10-01",
          "retrieved_at": "2026-12-08T23:00:00+00:00",
          "excerpt": [{"observation_date": "2026-10-01", SERIES: "105"},
                      {"observation_date": "2025-10-01", SERIES: "100"}],
          "publication_date": None, "yoy_percent": 5.0}


def evidence(result, reference):
    return {"item_id": ITEM["item_id"], "check": "R09", "result": result,
            "reference": reference, "excerpt": "Synthetic size chart audit",
            "recorded_at": "2026-12-08T21:00:00+00:00"}


def audit():
    matrix = [
        ("applicable macro", {}, MARKET, "reject", "market", "contradicted", "weak"),
        ("category mismatch", {}, MARKET | {"category": "Men"}, "abstain", "market", "unverified", "unavailable"),
        ("invalid endpoint", {}, MARKET | {"url": "https://example.invalid"}, "abstain", "market", "unverified", "unavailable"),
        ("inconsistent quotation", {}, MARKET | {"yoy_percent": 2}, "abstain", "market", "unverified", "unavailable"),
        ("future retrieval", {}, MARKET | {"retrieved_at": "2026-12-10T00:00:00+00:00"},
         "abstain", "market", "unverified", "unavailable"),
        ("missing claim evidence", {"R09": []}, None, "abstain", "R09", "unverified", None),
        ("buyer assertion", {"R09": [evidence("fail", "QA-1")]}, None, "reject", "R09", "contradicted", "weak"),
        ("opposing buyer assertions", {"R09": [evidence("fail", "QA-1"), evidence("pass", "QA-2")]},
         None, "abstain", "R09", "conflict", "weak"),
    ]
    report = []
    for case, checks, market, expected, claim, status, reliability in matrix:
        trace = assess(ITEM, checks, market, 3 if market else None, as_of=CLOCK)
        found = next(row for row in trace["claims"] if row["id"] == claim)
        assert (trace["conclusion"], found["status"]) == (expected, status), case
        if reliability:
            assert all(row["verification"]["reliability"] == reliability for row in found["evidence"]), case
        assert any(found["claim"] in line and status in line for line in trace["decision_reasons"]), case
        assert trace["uncertainty"] and any(edge["from"] == claim for edge in trace["edges"]), case
        if market:
            assert trace["eligibility"] == trace["without_external"] == "allow", case
        if status == "conflict":
            assert {row["relation"] for row in found["evidence"]} == {"supports", "contradicts"}, case
        report.append({"case": case, "decision": expected, "claim_status": status, "reliability": reliability})
    stale = assess(ITEM, {}, MARKET, 3, as_of=datetime(2027, 2, 1, tzinfo=timezone.utc))
    verification = stale["claims"][-1]["evidence"][0]["verification"]
    assert stale["conclusion"] == "abstain" and verification["temporal_validity"] == "stale"
    report.append({"case": "stale observation", "decision": "abstain", "temporal_validity": "stale"})
    return {"fixture_cases_passed": len(report), "human_interactions": 0, "cases": report}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
