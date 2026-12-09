import io
from http.client import IncompleteRead
import json
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from novarithm.copilot.__main__ import conversation, counts
from novarithm.copilot.market import retrieve
from novarithm.copilot.reasoning import CHECKS, assess


def attestation(result, reference="QA-1"):
    return {"result": result, "reference": reference, "excerpt": "Listing review finding",
            "check": "R07", "item_id": "A", "recorded_at": "2026-06-01T12:00:00+00:00"}


class CopilotTests(unittest.TestCase):
    def test_unsupported_and_conflicting_claims(self):
        product = {"item_id": "A", "is_complete": "1", "shop_main_cate": "Shoes"}
        self.assertEqual(assess(product, {"R07": []})["conclusion"], "abstain")
        trace = assess(product, {"R07": [attestation("pass"), attestation("fail", "QA-2")]})
        self.assertEqual(trace["conclusion"], "abstain")
        self.assertEqual(trace["claims"][1]["status"], "conflict")
        self.assertEqual({edge["relation"] for edge in trace["edges"]
                          if edge["to"] == "R07"}, {"assessed_for", "supports", "contradicts"})

    def test_all_five_cli_reversals_are_logged_as_fixtures(self):
        product = {"item_id": "DEMO", "is_complete": "1", "shop_main_cate": "Women Apparel"}
        reasons = {code: {"code": code, "name": label} for code, label in CHECKS.items()}
        turns = []
        for code in CHECKS:
            turns.extend(["select DEMO", f"challenge {code}",
                          f"submit {code} fail fixture-reference confirms failed audit"])
        with TemporaryDirectory() as work:
            log = Path(work) / "test.jsonl"
            with patch("novarithm.copilot.__main__.load_catalog",
                       return_value=({"DEMO": product}, {}, reasons, dict.fromkeys(CHECKS, 0))), \
                 patch("novarithm.copilot.__main__.retrieve", return_value={"error": "offline fixture"}), \
                 patch("builtins.input", side_effect=[*turns, "quit"]), \
                 patch("sys.stdout", new_callable=io.StringIO):
                conversation(Path(work), log, "fixture")
            rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
            reversals = [row for row in rows if row["reversal"]]
            self.assertEqual(len(reversals), 5)
            self.assertTrue(all(row["graph"]["conclusion"] == "reject" for row in reversals))
            self.assertEqual(counts(log)["reversals"], 0)
            self.assertEqual(counts(log)["fixtures"], 15)

    def test_bls_provenance_and_market_policy(self):
        samples = [{"observation_date": f"{year}-06-01", "CUUR0000SEAE": value}
                   for year, value in (("2025", "100"), ("2026", "105"))]
        data = b"observation_date,CUUR0000SEAE\n2025-06-01,100\n2026-06-01,105\n2026-07-01,106\n"
        url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CUUR0000SEAE&cosd=2023-01-01"
        def opener(request_url, timeout):
            self.assertEqual(request_url, url)
            response = io.BytesIO(data)
            response.geturl = lambda: url
            return response

        record = retrieve("Shoes", opener=opener)
        self.assertEqual(record["url"], url)
        self.assertEqual(record["excerpt"], samples[::-1])
        self.assertEqual(record["event_date"], "2026-06-01")
        self.assertEqual(record["latest_available_date"], "2026-07-01")
        self.assertIsNone(record["publication_date"])
        self.assertTrue(record["retrieved_at"].endswith("+00:00"))
        product = {"item_id": "A", "is_complete": "1", "shop_main_cate": "Shoes"}
        record["retrieved_at"] = "2026-07-01T12:00:00+00:00"
        trace = assess(product, {}, record, 3, today=date(2026, 7, 1))
        self.assertEqual((trace["without_external"], trace["conclusion"]), ("allow", "reject"))
        self.assertEqual(assess(product, {}, record, 3, today=date(2026, 12, 1))["conclusion"], "abstain")
        self.assertEqual(assess(product, {}, record, 3, today=date(2026, 5, 1))["conclusion"], "abstain")
        self.assertEqual(trace["eligibility"], "allow")
        for changed in (
            {"category": "Men"}, {"url": "https://example.com"}, {"yoy_percent": 1},
            {"retrieved_at": "2026-07-02T00:00:00+00:00"},
        ):
            invalid = assess(product, {}, record | changed, 3, today=date(2026, 7, 1))
            self.assertEqual(invalid["conclusion"], "abstain")
            self.assertEqual(invalid["claims"][-1]["evidence"][0]["verification"]["reliability"], "unavailable")

    def test_duplicate_missing_and_future_evidence(self):
        product = {"item_id": "A", "is_complete": "1", "listing_batch": "B02",
                   "shop_history": {"batch": "B03", "cum_sku": "999"}}
        as_of = datetime(2026, 7, 1, tzinfo=timezone.utc)
        original = attestation("fail")
        duplicate = original | {"reference": " qa-1 ", "excerpt": "Same reference, paraphrased"}
        trace = assess(product, {"R07": [original, duplicate]}, as_of=as_of)
        self.assertEqual(len(trace["claims"][1]["evidence"]), 1)
        self.assertEqual(trace["claims"][1]["evidence"][0]["verification"]["reliability"], "weak")
        self.assertEqual(trace["conclusion"], "reject")
        self.assertIsNone(next(n for n in trace["nodes"] if n["kind"] == "shop_history")
                          ["data"]["value"]["listing_batch_history"])
        for changed in ({"reference": ""}, {"item_id": "B"}, {"check": "R09"},
                        {"recorded_at": "2026-07-02T00:00:00+00:00"}):
            trace = assess(product, {"R07": [original | changed]}, as_of=as_of)
            self.assertEqual(trace["conclusion"], "abstain")
        self.assertEqual(assess({}, {})["conclusion"], "abstain")

    def test_natural_language_and_override_leave_recommendation_intact(self):
        product = {"item_id": "H-000001", "is_complete": "1", "shop_main_cate": "Women Apparel"}
        lines = ["Please review H-000001", "Why did you recommend it?", "Check the size chart",
                 "New evidence: fail QA-9 size chart absent", "Can you reassess this item?",
                 "override allow R09 Approved exception", "Show contradictions", "quit"]
        with TemporaryDirectory() as work:
            log = Path(work) / "test.jsonl"
            with patch("novarithm.copilot.__main__.load_catalog",
                       return_value=({product["item_id"]: product}, {}, {"R09": {}}, {"R09": 0})), \
                 patch("novarithm.copilot.__main__.retrieve", return_value={"error": "offline fixture"}), \
                 patch("builtins.input", side_effect=lines), patch("sys.stdout", new_callable=io.StringIO):
                conversation(Path(work), log, "fixture")
            rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(rows), 7)
            self.assertTrue(rows[3]["reversal"])
            self.assertEqual(rows[3]["graph"]["change"]["claim"]["id"], "R09")
            self.assertEqual(rows[5]["override"]["decision"], "allow")
            self.assertEqual(rows[5]["graph"]["conclusion"], "reject")

    def test_prediction_bridge_respects_temporal_cutoff_and_keeps_eligibility(self):
        from novarithm.copilot.predictions import load_predictions, prediction_for

        with TemporaryDirectory() as work:
            path = Path(work) / "predictions.csv"
            path.write_text("item_id,score,decision\nA,0.95,\u653e\u884c\n", encoding="utf-8")
            predictions = load_predictions(path, "B04")
            product = {"item_id": "A", "listing_batch": "B04", "is_complete": "-1"}
            self.assertIsNone(prediction_for(product, predictions))
            self.assertIsNone(prediction_for(product | {"listing_batch": "B03"}, predictions))
            product["listing_batch"] = "B05"
            prediction = prediction_for(product, predictions)
            trace = assess(product, {}, prediction=prediction)
            self.assertEqual(trace["commercial_prediction"]["ranking_score"], 0.95)
            self.assertEqual(trace["conclusion"], "reject")
            self.assertTrue(any(node["kind"] == "commercial_prediction" for node in trace["nodes"]))




    def test_interrupted_provider_response_abstains_with_provenance(self):
        class Interrupted(io.BytesIO):
            def geturl(self):
                return "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CUUR0000SEAE&cosd=2023-01-01"

            def read(self, size=-1):
                raise IncompleteRead(b"partial", 120)

        market = retrieve("Shoes", opener=lambda url, timeout: Interrupted())
        self.assertIn("IncompleteRead", market["error"])
        self.assertIn("retrieved_at", market)
        trace = assess({"is_complete": "1", "shop_main_cate": "Shoes"}, {}, market, cap=3)
        self.assertEqual(trace["conclusion"], "abstain")
        self.assertEqual(trace["eligibility"], "allow")
        self.assertEqual(trace["claims"][-1]["evidence"][0]["verification"]["reliability"], "unavailable")
