"""Validate the optional dashboard details against the frozen submission."""
import json
import math

TIERS = ("S", "A", "B", "C", "D")
GAINS = (15, 7, 3, 1, 0)


def attach_details(predictions, details_path):
    if details_path is None:
        return predictions
    details = json.loads(details_path.read_text(encoding="utf-8"))
    if details["schema_version"] != 1 or set(details["items"]) != set(predictions):
        raise ValueError("Details must cover the exact submission population.")
    joined = {}
    for item, prediction in predictions.items():
        if (prediction["artifact_sha256"] != details["submission_sha256"]
                or prediction["trained_through"] != details["trained_through"]):
            raise ValueError("Dashboard details do not match submission digest and cutoff.")
        probabilities = details["items"][item]["probabilities"]
        if set(probabilities) != set(TIERS):
            raise ValueError("Invalid predicted tiers.")
        values = [probabilities[tier] for tier in TIERS]
        if (not all(math.isfinite(value) and 0 <= value <= 1 for value in values)
                or not math.isclose(sum(values), 1, abs_tol=1e-8)
                or not math.isclose(sum(p * g for p, g in zip(values, GAINS)) / 15,
                                    prediction["ranking_score"], abs_tol=1e-9)):
            raise ValueError("Tier probabilities disagree with the expected-gain score.")
        joined[item] = {**prediction, "predicted_tier": TIERS[values.index(max(values))],
                        "tier_probabilities": probabilities, "model_id": details.get("model_id"),
                        "model_config": details.get("model_config")}
    return joined
