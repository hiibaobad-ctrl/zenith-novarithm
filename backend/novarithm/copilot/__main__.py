"""Run with python -m novarithm.copilot --package PATH."""
import argparse
from collections import Counter
import csv
import hashlib
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import sys
from uuid import uuid4

from .dialogue import route
from .market import retrieve
from .predictions import load_predictions, prediction_for
from .reasoning import CHECKS, assess

FIELDS = ("item_id", "attr_vals", "shop_main_cate", "cate_code", "score_band",
          "fulfillment_mode", "price", "has_price_ref", "is_complete", "is_similar", "listing_batch")


def read_rows(package, name):
    with (package / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def load_catalog(package):
    names = ("test_public.csv", "train.csv", "shop_hist_monthly.csv",
             "baseline_scores.csv", "audit_reason_dict.csv", "human_review_sample.csv")
    manifest = json.loads((package / "MANIFEST.json").read_text(encoding="utf-8-sig"))
    sources = {}
    for name in names:
        digest = hashlib.sha256((package / name).read_bytes()).hexdigest()
        if digest != manifest[name]["sha256"]:
            raise ValueError(f"{name} differs from the official package manifest.")
        sources[name] = {"file": name, "sha256": digest}
    history = {(row["shop_id"], row["batch"]): {key: value for key, value in row.items()
                                              if key != "shop_id"}
               for row in read_rows(package, "shop_hist_monthly.csv")}
    products = {}
    for name in names[:2]:
        for row in read_rows(package, name):
            products[row["item_id"]] = {
                **{key: row[key] for key in FIELDS}, "listing_source": sources[name],
                "shop_history": history.get((row["shop_id"], row["listing_batch"])),
                "shop_history_source": sources["shop_hist_monthly.csv"],
            }
    baseline = {row["item_id"]: {key: row[key] for key in ("score", "verdict", "top3_reasons")}
                for row in read_rows(package, "baseline_scores.csv")}
    reasons = {row["code"]: row for row in read_rows(package, "audit_reason_dict.csv")}
    precedents = Counter()
    for row in read_rows(package, "human_review_sample.csv"):
        if row["human_verdict"] != row["machine_verdict"]:
            precedents.update(set(re.findall(r"R\d{2}", row["human_note"])))
    return products, baseline, reasons, precedents


def append_event(path, event):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event, ensure_ascii=False) + "\n")


def counts(path):
    totals = Counter()
    if path.exists():
        with path.open(encoding="utf-8") as file:
            for line in file:
                row = json.loads(line)
                if row["origin"] == "human":
                    totals["turns"] += 1
                    totals["retrievals"] += int(bool(row["retrieval_attempt"] and "query" in row["retrieval_attempt"]))
                    totals["successful_retrievals"] += int(bool(
                        row["retrieval_attempt"] and "excerpt" in row["retrieval_attempt"]
                    ))
                    totals["reversals"] += int(row["reversal"])
                else:
                    totals["fixtures"] += 1
    return dict.fromkeys(("turns", "retrievals", "successful_retrievals", "reversals", "fixtures"), 0) | totals


HELP = """select ITEM | explain | attributes | shop | market | cap PERCENT
challenge R02|R03|R05|R07|R09
submit CODE pass|fail REFERENCE_ID FINDING
override allow|reject CODE REASON | graph | conflicts | ranking | count | quit
Try "Why did you recommend this?", "Check the size chart", or ask to reassess this item."""


def conversation(package, path, origin, predictions=None):
    products, baseline, reasons, precedents = load_catalog(package)
    session = str(uuid4())
    product = decision = market = cap = None
    checks = {}
    active_check = None
    first_decisions = {}
    candidate = next((row for item, row in products.items()
                      if item not in baseline and row["is_complete"] == "1"
                      and row["shop_main_cate"] == "Women Apparel"), None)
    print(HELP)
    if candidate:
        print(f"Try select {candidate['item_id']} for a live US apparel buying exercise.")
    while True:
        try:
            line = input("Buyer> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        command, arg = route(line, active_check)
        if command == "quit":
            break
        if command == "count":
            print(counts(path))
            continue
        fetch = override = None
        previous = decision
        try:
            if command == "select":
                product = products[arg]
                checks, first_decisions = {}, {}
                active_check = None
                market = cap = previous = None
                fetch = market = retrieve(product["shop_main_cate"])
            elif product is None:
                print("Select a product first.")
                continue
            elif command == "market":
                fetch = market = retrieve(product["shop_main_cate"])
            elif command == "cap":
                limit = float(arg)
                if not math.isfinite(limit):
                    raise ValueError("Enter a finite CPI threshold.")
                cap = limit
            elif command == "challenge":
                if arg not in CHECKS:
                    raise ValueError("Choose a supported audit code.")
                first_decisions.setdefault(arg, decision)
                checks.setdefault(arg, [])
                active_check = arg
                print(reasons[arg], "Historical disagreements for this reason:", precedents[arg])
            elif command == "submit":
                code, result, reference, excerpt = arg.split(maxsplit=3)
                if code not in checks or result not in {"pass", "fail"}:
                    raise ValueError("Open a challenge and provide pass or fail plus the evidence reference.")
                checks[code].append({"result": result, "reference": reference, "excerpt": excerpt,
                                     "item_id": product["item_id"], "check": code,
                                     "recorded_at": datetime.now(timezone.utc).isoformat()})
            elif command == "override":
                outcome, code, reason = arg.split(maxsplit=2)
                if outcome not in {"allow", "reject"} or code not in reasons:
                    raise ValueError("Use allow or reject with an official audit code and reason.")
                override = {"decision": outcome, "code": code, "reason": reason}
            elif command not in {"explain", "attributes", "shop", "graph", "conflicts", "reassess", "ranking"}:
                print(HELP)
                continue
        except (KeyError, ValueError) as error:
            print("Input error", error)
            continue
        trace = assess(product, checks, market, cap,
                       prediction=prediction_for(product, predictions or {}))
        decision = trace["conclusion"]
        trace["change"] = {"from": previous, "to": decision, "trigger": command}
        if command == "submit":
            trace["change"]["claim"] = next(claim for claim in trace["claims"] if claim["id"] == code)
        reversal = False
        if command == "submit":
            original = first_decisions.get(code)
            reversal = {original, decision} == {"allow", "reject"} and (
                decision != previous and
                next(claim["status"] for claim in trace["claims"] if claim["id"] == code)
                in {"supported", "contradicted"}
            )
            if reversal:
                first_decisions.pop(code)
        if command == "challenge":
            trace["audit_context"] = {"dictionary_row": reasons[arg],
                                      "historical_disagreements": precedents[arg],
                                      "source": "human_review_sample.csv (aggregate, diagnostic only)"}
        if command == "explain":
            trace["baseline_context"] = baseline.get(product["item_id"])
        append_event(path, {"time": datetime.now(timezone.utc).isoformat(), "session": session,
                            "origin": origin, "turn": line, "previous": previous,
                            "retrieval_attempt": fetch, "reversal": reversal,
                            "override": override, "graph": trace})
        if command in {"graph", "market", "explain"}:
            print(json.dumps(trace, ensure_ascii=False, indent=2))
        elif command == "ranking":
            print(trace["commercial_prediction"] or "No eligible ranking prediction supplied.")
        elif command == "conflicts":
            print([claim for claim in trace["claims"] if claim["status"] == "conflict"])
        elif command == "attributes":
            print(product["attr_vals"] or "Attributes absent")
        elif command == "shop":
            print("Listing-day shop score band", product["score_band"])
        elif override:
            print("Buyer override recorded", override["decision"])
        if previous and previous != decision:
            print(f"Recommendation changed from {previous} to {decision}.", *trace["decision_reasons"])
        print(decision.upper(), "|", ", ".join(
            f"{claim['id']}={claim['status']}" for claim in trace["claims"]
        ), "|", trace["uncertainty"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path)
    parser.add_argument("--log", type=Path, default=Path("logs/copilot.jsonl"))
    parser.add_argument("--predictions", type=Path)
    parser.add_argument("--trained-through")
    parser.add_argument("--count", action="store_true")
    args = parser.parse_args()
    if args.count:
        print(counts(args.log))
    elif not args.package:
        parser.error("--package is required for conversation")
    else:
        predictions = load_predictions(args.predictions, args.trained_through) if args.predictions else {}
        origin = "human" if sys.stdin.isatty() else "fixture"
        log = args.log if origin == "human" or args.log != Path("logs/copilot.jsonl") else Path("logs/copilot-fixture.jsonl")
        conversation(args.package, log, origin, predictions)


if __name__ == "__main__":
    main()
