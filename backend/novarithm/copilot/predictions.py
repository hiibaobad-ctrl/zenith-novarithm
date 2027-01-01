"""Read-only adapter for the existing Prediction Engine submission CSV."""
import csv
import hashlib
import io
import math
import re


def load_predictions(path, trained_through):
    if not trained_through or not re.fullmatch(r"B\d{2}", trained_through):
        raise ValueError("Supply the engine training cutoff as --trained-through Bnn.")
    payload = path.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    rows = csv.DictReader(io.StringIO(payload.decode("utf-8-sig")))
    if rows.fieldnames != ["item_id", "score", "decision"]:
        raise ValueError("Expected prediction CSV columns item_id,score,decision.")
    predictions = {}
    for row in rows:
        item = row["item_id"]
        score = float(row["score"])
        if (not item or item in predictions or not math.isfinite(score) or not 0 <= score <= 1
                or row["decision"] not in {"\u653e\u884c", "\u9a73\u56de"}):
            raise ValueError("Invalid or duplicate prediction row.")
        predictions[item] = {"item_id": item, "ranking_score": score, "engine_decision": row["decision"],
                             "trained_through": trained_through, "artifact_sha256": digest,
                             "source": path.name, "cutoff_provenance": "operator declared"}
    return predictions


def prediction_for(product, predictions):
    record = predictions.get(product["item_id"])
    batch = product.get("listing_batch", "")
    if record and re.fullmatch(r"B\d{2}", batch) and record["trained_through"] < batch:
        return record
    return None
