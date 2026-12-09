import json
from http.server import HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from novarithm.web.__main__ import Workspace, handler_for
from novarithm.web.demo import demo_data, offline_demo_market
from novarithm.web.journal import Journal


class IntegrationTests(unittest.TestCase):
    def test_hajar_contract_and_private_demo(self):
        origin = "http://localhost:5173"
        with TemporaryDirectory() as root:
            journal = Journal(Path(root) / "demo.jsonl", "rehearsal")
            catalog, predictions = demo_data()
            workspace = Workspace(catalog, predictions, journal, offline_demo_market, synthetic=True)
            with HTTPServer(("127.0.0.1", 0), handler_for(workspace, origin)) as server:
                base = f"http://127.0.0.1:{server.server_port}"
                worker = Thread(target=server.serve_forever, daemon=True)
                worker.start()
                try:
                    path = base + "/api/copilot/query"
                    with urlopen(Request(path, headers={"Origin": origin}, method="OPTIONS")) as response:
                        self.assertEqual(response.headers["Access-Control-Allow-Origin"], origin)
                    payload = json.dumps({"product_id": "DEMO-001",
                                          "question": "Why did you recommend this?"}).encode()
                    headers = {"Content-Type": "application/json", "Origin": origin}
                    with urlopen(Request(path, payload, headers)) as response:
                        data = json.load(response)
                    self.assertTrue(data["synthetic"])
                    self.assertIn("Listing materials", data["answer"])
                    self.assertEqual(data["prediction"]["predicted_tier"], "S")
                    self.assertEqual(data["trace"]["eligibility"], "allow")
                    self.assertNotIn("verified", {row["verification_status"] for row in data["evidence"]})
                    with self.assertRaises(HTTPError) as exc:
                        urlopen(Request(path, payload, {**headers, "Origin": "https://example.invalid"}))
                    self.assertEqual(exc.exception.code, 403)
                    self.assertEqual(journal.counts()["verified"], 0)
                    self.assertEqual(workspace.sessions, {})
                finally:
                    server.shutdown()
                    worker.join()
