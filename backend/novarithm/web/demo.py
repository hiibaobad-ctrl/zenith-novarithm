"""Explicit synthetic judge demonstration. No competition records or external calls."""
from novarithm.copilot.reasoning import CHECKS


def demo_data():
    products, predictions = {}, {}
    samples = [
        ("DEMO-001", "Women Apparel", "Synthetic woven shirt", "1", [.55, .15, .1, .1, .1]),
        ("DEMO-002", "Shoes", "Synthetic walking shoe", "-1", [.19, .35, .2, .16, .1]),
        ("DEMO-003", "Home & Living", "Synthetic storage basket", "", [.05, .1, .2, .25, .4]),
    ]
    gains = [15, 7, 3, 1, 0]
    for item, category, label, complete, p in samples:
        products[item] = {"item_id": item, "shop_main_cate": category, "attr_vals": label,
                          "is_complete": complete, "listing_batch": "B06",
                          "listing_source": {"file": "test_public.csv", "synthetic": True}}
        predictions[item] = {"item_id": item, "trained_through": "B05", "synthetic": True,
                             "model_id": "synthetic-fixture", "source": "built-in synthetic fixture",
                             "ranking_score": sum(g * v for g, v in zip(gains, p)) / 15,
                             "predicted_tier": "SABCD"[p.index(max(p))],
                             "tier_probabilities": dict(zip("SABCD", p))}
    reasons = {code: {"name": title, "desc": "Synthetic review exercise"}
               for code, title in CHECKS.items()}
    return (products, {}, reasons, {}), predictions


def offline_demo_market(category):
    return {"error": "Live retrieval is disabled for synthetic demonstration rows."}
