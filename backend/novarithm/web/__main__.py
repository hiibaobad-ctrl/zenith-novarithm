"""Local HTTP application over the frozen predictor and E008 assessment engine."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import math
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from novarithm.copilot.__main__ import load_catalog
from novarithm.copilot.dialogue import route
from novarithm.copilot.market import retrieve
from novarithm.copilot.predictions import load_predictions, prediction_for
from novarithm.copilot.reasoning import CHECKS, assess

from .artifacts import attach_details
from .compat import query
from .demo import demo_data, offline_demo_market
from .journal import Journal

STATIC = Path(__file__).with_name("static")


class Workspace:
    def __init__(self, catalog, predictions, journal, fetch=retrieve, *, synthetic=False):
        products, self.baseline, self.reasons, self.precedents = catalog
        self.products = {item: product for item, product in products.items()
                         if product["listing_source"]["file"] == "test_public.csv"}
        self.predictions = {item: prediction for item, product in self.products.items()
                            if (prediction := prediction_for(product, predictions))}
        self.ranks = {item: rank for rank, item in enumerate(sorted(
            self.predictions, key=lambda item: (-self.predictions[item]["ranking_score"], item)
        ), 1)}
        self.journal = journal
        self.fetch = fetch
        self.synthetic = synthetic
        self.sessions = {}

    def discover(self, query="", category="", page=1):
        query = query.casefold()
        products = [
            {"item": item, "category": p["shop_main_cate"], "attributes": p["attr_vals"],
             "rank": self.ranks.get(item), "prediction": self.predictions.get(item)}
            for item, p in self.products.items()
            if (not category or p["shop_main_cate"] == category)
            and query in " ".join((item, p["shop_main_cate"], p["attr_vals"])).casefold()
        ]
        products.sort(key=lambda row: (row["rank"] is None, row["rank"] or 0, row["item"]))
        offset = (page - 1) * 15
        return {"products": products[offset:offset + 15], "total": len(products),
                "catalog_size": len(self.products), "scored": len(self.ranks),
                "categories": sorted({p["shop_main_cate"] for p in self.products.values()}),
                "mode": "synthetic_demo" if self.synthetic else self.journal.mode, "counts": self.journal.counts()}

    def open_session(self):
        token = uuid4().hex
        self.sessions[token] = {}
        return token

    def turn(self, token, item, action, values):
        if token not in self.sessions or item not in self.products:
            raise ValueError("Start a session and select a public product.")
        session = self.sessions[token]
        current = session.get(item)
        if not current and action != "select":
            raise ValueError("Select a product first.")
        state = deepcopy(current) if current else {
            "checks": {}, "opened": {}, "active": None, "market": None, "cap": None,
            "trace": None, "history": [], "messages": [],
        }
        product = self.products[item]
        previous = state["trace"]["conclusion"] if state["trace"] else None
        retrieval = override = introduced = None
        original = None
        code = values.get("code")
        question = (values.get("text") or "").strip()
        if action == "chat":
            action, argument = route(question, state["active"])
            if action == "challenge":
                code = argument
            elif action == "submit":
                code, result, reference, excerpt = argument.split(maxsplit=3)
                values = {"result": result, "reference": reference, "excerpt": excerpt}
            elif action == "cap":
                values = {"limit": argument}
            elif action not in {"explain", "attributes", "shop", "market", "graph",
                                "conflicts", "reassess", "ranking"}:
                raise ValueError("Try asking why, about the shop, for market evidence, or to check the size chart.")
        if action == "market":
            retrieval = state["market"] = self.fetch(product["shop_main_cate"])
        elif action == "cap":
            cap = values.get("limit")
            state["cap"] = float(cap) if cap not in (None, "") else None
            if state["cap"] is not None and not math.isfinite(state["cap"]):
                raise ValueError("Enter a finite CPI limit.")
        elif action == "challenge":
            if code not in CHECKS:
                raise ValueError("Choose a supported check.")
            state["active"] = code
            state["checks"].setdefault(code, [])
            state["opened"].setdefault(code, {"initial": previous, "challenge": question or CHECKS[code]})
        elif action == "submit":
            result = values.get("result")
            reference = (values.get("reference") or "").strip()
            excerpt = (values.get("excerpt") or "").strip()
            original = state["opened"].get(code)
            if code not in state["checks"] or result not in {"pass", "fail"} or not reference or not excerpt:
                raise ValueError("Open a check and provide a pass/fail finding and source reference.")
            introduced = {"result": result, "reference": reference, "excerpt": excerpt,
                          "item_id": item, "check": code,
                          "recorded_at": datetime.now(timezone.utc).isoformat()}
            state["checks"][code].append(introduced)
        elif action == "override":
            if code not in self.reasons or values.get("decision") not in {"allow", "reject"} or not question:
                raise ValueError("Choose an official reason and describe the override.")
            override = {"decision": values["decision"], "code": code, "reason": question,
                        "recorded_at": datetime.now(timezone.utc).isoformat()}
            state["history"].append(override)
        elif action not in {"select", "explain", "attributes", "shop", "graph", "conflicts", "reassess", "ranking"}:
            raise ValueError("Unknown action.")
        trace = assess(product, state["checks"], state["market"], state["cap"],
                       prediction=self.predictions.get(item))
        revised = trace["conclusion"]
        opened_claim = next((claim for claim in trace["claims"] if claim["id"] == code), None)
        overturned = bool(original and {original["initial"], revised} == {"allow", "reject"}
                          and revised != previous and opened_claim["status"] in {"supported", "contradicted"})
        if overturned:
            state["opened"].pop(code)
        explanations = "; ".join(trace["decision_reasons"])
        answer = {
            "attributes": product["attr_vals"] or "Listing attributes are unavailable.",
            "shop": f"Listing-day shop score band: {product.get('score_band') or 'unavailable'}.",
            "market": (retrieval or {}).get("error", "Retrieved category-level price observations. Inspect Market in the evidence graph."),
            "conflicts": ", ".join(claim["claim"] for claim in trace["claims"]
                                   if claim["status"] == "conflict") or "No contradictions among the assessed claims.",
            "ranking": (f"Expected-gain score: {self.predictions[item]['ranking_score']:.4f}."
                        if item in self.predictions else "No matching frozen prediction."),
            "override": "Buyer override saved separately. The assessment remains " + revised + ".",
            "challenge": ("Opened review: " + CHECKS.get(code, "")),
        }.get(action, f"{revised.title()}. {explanations}")
        if action == "market" and previous != revised:
            answer += f" Recommendation changed to {revised}."
        state["messages"].append({"buyer": question or action.replace("_", " ").title(), "reply": answer})
        state["trace"] = trace
        change = {"initial": original["initial"] if original else previous or revised,
                  "challenge": original["challenge"] if original else question if action == "challenge" else None,
                  "introduced": introduced, "revised": revised, "overturned": overturned,
                  "reason": opened_claim["claim"] + ": " + opened_claim["status"] if opened_claim else explanations}
        sequence = self.journal.append({"kind": action, "session": token, "item": item,
                                        "previous": previous, "question": question, **change,
                                        "retrieval_attempt": retrieval, "override": override, "graph": trace})
        session[item] = state
        return {"trace": trace, "rank": self.ranks.get(item), "active": state["active"],
                "messages": state["messages"], "overrides": state["history"], "change": change,
                "sequence": sequence, "checks": CHECKS, "reasons": self.reasons,
                "audit_context": {"reason": self.reasons.get(state["active"]),
                                  "historical_disagreements": self.precedents.get(state["active"], 0)},
                "counts": self.journal.counts()}


def handler_for(workspace, frontend_origin=None):
    class Handler(BaseHTTPRequestHandler):
        def respond(self, status, body, media="application/json"):
            data = json.dumps(body, ensure_ascii=False).encode() if media == "application/json" else body
            self.send_response(status)
            self.send_header("Content-Type", media + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
            if frontend_origin and self.headers.get("Origin") == frontend_origin:
                self.send_header("Access-Control-Allow-Origin", frontend_origin)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()
            self.wfile.write(data)

        def local_host(self):
            port = self.server.server_port
            return self.headers.get("Host") in {f"127.0.0.1:{port}", f"localhost:{port}"}

        def do_GET(self):
            if not self.local_host():
                self.respond(403, {"error": "Use the local workspace address."})
                return
            url = urlsplit(self.path)
            if url.path == "/api/products":
                query = parse_qs(url.query)
                try:
                    self.respond(200, workspace.discover(query.get("q", [""])[0],
                                                         query.get("category", [""])[0],
                                                         max(1, int(query.get("page", ["1"])[0]))))
                except ValueError:
                    self.respond(400, {"error": "Invalid page."})
                return
            files = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                     "/style.css": ("style.css", "text/css")}
            if url.path in files:
                filename, media = files[url.path]
                self.respond(200, (STATIC / filename).read_bytes(), media)
            else:
                self.respond(404, {"error": "Unknown resource."})

        def do_OPTIONS(self):
            allowed = self.local_host() and frontend_origin and self.headers.get("Origin") == frontend_origin
            self.respond(200 if allowed else 403, {})

        def do_POST(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if self.headers.get_content_type() != "application/json" or not 0 < length <= 8192:
                    raise ValueError("Send a JSON request of at most 8 KiB.")
                payload = self.rfile.read(length)
                if not self.local_host() or self.headers.get("Origin") not in (None, f"http://{self.headers['Host']}", frontend_origin):
                    self.respond(403, {"error": "Use the local workspace address."})
                    return
                data = json.loads(payload)
                if not isinstance(data, dict) or not all(isinstance(v, str) or v is None for v in data.values()):
                    raise ValueError("Expected a flat JSON request.")
                if self.path == "/api/session":
                    self.respond(200, {"session": workspace.open_session()})
                elif self.path == "/api/copilot/query":
                    self.respond(200, query(workspace, data.get("product_id"), data.get("question")))
                elif self.path == "/api/turn":
                    self.respond(200, workspace.turn(data.get("session"), data.get("item"),
                                                     data.get("action"), data))
                else:
                    self.respond(404, {"error": "Unknown resource."})
            except (ValueError, TypeError, AttributeError) as error:
                self.respond(400, {"error": str(error), "detail": str(error)})

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path)
    parser.add_argument("--predictions", type=Path)
    parser.add_argument("--details", type=Path)
    parser.add_argument("--trained-through")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--mode", choices=("rehearsal", "human"), default="rehearsal")
    parser.add_argument("--log", type=Path)
    parser.add_argument("--verify", type=int)
    parser.add_argument("--review-queue", action="store_true")
    parser.add_argument("--confirm-reversal", action="store_true")
    parser.add_argument("--note", default="")
    parser.add_argument("--usefulness", type=int, choices=range(1, 6))
    parser.add_argument("--assessment", default="", help="Participant's recorded usefulness assessment.")
    parser.add_argument("--evidence-result", choices=("verified", "unverified", "contradicted", "not_applicable"))
    parser.add_argument("--demo", action="store_true", help="Run explicit synthetic fixtures in rehearsal mode.")
    parser.add_argument("--frontend-origin", choices=("http://127.0.0.1:5173", "http://localhost:5173"))
    args = parser.parse_args()
    if args.demo and (args.mode != "rehearsal" or args.package or args.predictions or args.details):
        parser.error("--demo requires rehearsal mode and cannot be mixed with real data.")
    journal = Journal(args.log or Path("logs/synthetic-demo.jsonl" if args.demo else f"logs/e009-{args.mode}.jsonl"), args.mode)
    if args.review_queue:
        print(json.dumps(journal.reviewer_queue(), ensure_ascii=False, indent=2))
        print(journal.counts())
        return
    if args.verify is not None:
        journal.verify(args.verify, args.note, usefulness=args.usefulness, assessment=args.assessment,
                       evidence_result=args.evidence_result, confirm_reversal=args.confirm_reversal)
        print(journal.counts())
        return
    if not (args.package or args.demo):
        parser.error("--package is required.")
    if args.details and not args.predictions:
        parser.error("--details requires --predictions.")
    predictions = (attach_details(load_predictions(args.predictions, args.trained_through), args.details)
                   if args.predictions else {})
    if args.demo:
        catalog, predictions = demo_data()
        workspace = Workspace(catalog, predictions, journal, offline_demo_market, synthetic=True)
    else:
        workspace = Workspace(load_catalog(args.package), predictions, journal)
    with HTTPServer(("127.0.0.1", args.port), handler_for(workspace, args.frontend_origin)) as server:
        print(f"NOVARITHM | http://127.0.0.1:{server.server_port}/ | {args.mode}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
