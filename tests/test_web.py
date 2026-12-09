import hashlib
from http.server import HTTPServer
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, ProxyHandler, build_opener

from novarithm.copilot.predictions import load_predictions
from novarithm.web.__main__ import Workspace, handler_for
from novarithm.web.artifacts import attach_details
from novarithm.web.journal import Journal


class WebJourneyTests(unittest.TestCase):
    def test_http_journey_and_rehearsal_integrity(self):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            journal = Journal(root / "rehearsal.jsonl", "rehearsal")
            item = "H-000001"
            submission = root / "submission.csv"
            submission.write_text(f"item_id,score,decision\n{item},1,\u653e\u884c\n", encoding="utf-8")
            details = root / "details.json"
            metadata = {"schema_version": 1, "trained_through": "B05",
                        "submission_sha256": hashlib.sha256(submission.read_bytes()).hexdigest(),
                        "items": {item: {"probabilities": {"S": 1, "A": 0, "B": 0, "C": 0, "D": 0}}}}
            details.write_text(json.dumps(metadata), encoding="utf-8")
            predictions = attach_details(load_predictions(submission, "B05"), details)
            product = {"item_id": item, "attr_vals": "Cotton shirt", "shop_main_cate": "Women Apparel",
                       "listing_batch": "B06", "is_complete": "1",
                       "listing_source": {"file": "test_public.csv", "sha256": "fixture"}}
            invalid = {"url": "https://example.com", "query": "fake", "category": "Women Apparel"}
            catalog = ({item: product}, {}, {"R09": {"name": "Sizing", "desc": "Check size chart"}}, {})
            workspace = Workspace(catalog, predictions, journal, fetch=lambda category: invalid)
            with HTTPServer(("127.0.0.1", 0), handler_for(workspace)) as server:
                base = f"http://127.0.0.1:{server.server_port}"
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                http = build_opener(ProxyHandler({}))

                def call(path, payload=None, headers=None):
                    request = Request(base + path, None if payload is None else json.dumps(payload).encode(),
                                      {"Content-Type": "application/json", **(headers or {})})
                    with http.open(request, timeout=5) as response:
                        return response.read()

                try:
                    self.assertIn(b"Product selection", call("/"))
                    self.assertIn(b"drawGraph", call("/app.js"))
                    self.assertIn(b".graph-row", call("/style.css"))
                    ranked = json.loads(call("/api/products?q=cotton"))["products"]
                    self.assertEqual((ranked[0]["rank"], ranked[0]["prediction"]["predicted_tier"]), (1, "S"))
                    token = json.loads(call("/api/session", {}))["session"]

                    def turn(action, **data):
                        return json.loads(call("/api/turn",
                                               dict(session=token, item=item, action=action, **data)))

                    self.assertEqual(turn("select")["trace"]["eligibility"], "allow")
                    self.assertEqual(turn("market")["trace"]["claims"][-1]["evidence"][0]
                                     ["verification"]["reliability"], "unavailable")
                    self.assertEqual(turn("cap", limit="3")["trace"]["conclusion"], "abstain")
                    turn("cap", limit="")
                    self.assertEqual(turn("chat", text="Check the size chart")["trace"]["conclusion"], "abstain")
                    rejected = turn("chat", text="New evidence: fail QA-01 missing US sizing")
                    self.assertTrue(rejected["change"]["overturned"])
                    self.assertEqual(rejected["change"]["initial"], "allow")
                    self.assertEqual(rejected["trace"]["conclusion"], "reject")
                    conflicting = turn("submit", code="R09", result="pass", reference="QA-02",
                                       excerpt="Size chart found in listing")
                    self.assertEqual(conflicting["trace"]["claims"][1]["status"], "conflict")
                    self.assertEqual(conflicting["trace"]["conclusion"], "abstain")
                    override = turn("override", decision="allow", code="R09", text="Fixture exception")
                    self.assertEqual(override["overrides"][0]["decision"], "allow")
                    self.assertEqual(override["trace"]["conclusion"], "abstain")
                    with self.assertRaises(HTTPError) as rejected_origin:
                        call("/api/session", {}, {"Origin": "https://example.com"})
                    self.assertEqual(rejected_origin.exception.code, 403)
                finally:
                    server.shutdown()
                    thread.join()

            reopened = Journal(journal.path, "rehearsal")
            self.assertEqual(reopened.counts(), {"verified": 0, "reversals": 0, "pending": 0, "rehearsal": 8})
            self.assertEqual(reopened.events[5]["introduced"]["reference"], "QA-01")
            with self.assertRaises(ValueError):
                reopened.verify(6, "Test fixtures cannot qualify", usefulness=4,
                                assessment="Fixture", evidence_result="verified")
            with self.assertRaises(ValueError):
                Journal(journal.path, "human")
            journal.path.write_text(journal.path.read_text(encoding="utf-8").replace("QA-01", "FAKE"),
                                    encoding="utf-8")
            with self.assertRaises(ValueError):
                Journal(journal.path, "rehearsal")
            metadata["submission_sha256"] = "incorrect"
            details.write_text(json.dumps(metadata), encoding="utf-8")
            with self.assertRaises(ValueError):
                attach_details(load_predictions(submission, "B05"), details)

    def test_verification_records_do_not_count_as_interactions(self):
        with TemporaryDirectory() as scratch:
            journal = Journal(Path(scratch) / "synthetic-human-mode-test.jsonl", "human")
            sequence = journal.append({"kind": "submit", "overturned": True, "initial": "allow",
                                       "revised": "reject", "challenge": "fixture check",
                                       "introduced": {"reference": "fixture"}, "reason": "fixture rationale"})
            self.assertEqual(journal.counts()["verified"], 0)
            review = {"usefulness": 4, "assessment": "Synthetic reviewer feedback", "evidence_result": "verified"}
            with self.assertRaises(ValueError):
                journal.verify(sequence, "Evidence not confirmed.", usefulness=4, assessment="Fixture",
                               evidence_result="unverified", confirm_reversal=True)
            journal.verify(sequence, "Temporary unit test of adjudication.", **review)
            self.assertEqual(journal.counts()["reversals"], 0)
            self.assertEqual(journal.reviewer_queue(), [])
            journal.verify(sequence, "Rechecking does not add an interaction.", confirm_reversal=True, **review)
            self.assertEqual(journal.counts(), {"verified": 1, "reversals": 1, "pending": 0, "rehearsal": 0})
            journal.verify(sequence, "Later contradictory source review.", usefulness=4,
                           assessment="Fixture", evidence_result="contradicted")
            self.assertEqual(journal.counts()["reversals"], 0)
