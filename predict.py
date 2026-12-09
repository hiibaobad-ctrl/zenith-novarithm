import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, LGBMRegressor
from threadpoolctl import threadpool_limits
from novarithm.models.experts import PARAMS
from experiments.e002c_frozen_transfer import FROZEN_THRESHOLD

from novarithm.features.structured import (
    read_data,
    build_features,
    CATEGORICAL,
)

TIERS = ["S", "A", "B", "C", "D"]
GAIN = np.array([15, 7, 3, 1, 0], dtype=float)


def load_costs(root):
    costs = pd.read_csv(root / "cost_matrix.csv")

    matrix = costs.pivot(
        index="true_tier",
        columns="decision",
        values="cost"
    ).reindex(TIERS)

    assert matrix.shape == (5, 2)
    assert not matrix.isna().any().any()

    return (
        matrix["\u653e\u884c"].to_numpy(dtype=float),
        matrix["\u9a73\u56de"].to_numpy(dtype=float)
    )


def write_details(path, submission, train, test, probabilities, model_id, model_config):
    details = {
        "schema_version": 1,
        "model_id": model_id,
        "model_config": model_config,
        "submission_sha256": hashlib.sha256(Path(submission).read_bytes()).hexdigest(),
        "trained_through": str(train["listing_batch"].max()),
        "items": {
            str(item): {"probabilities": dict(zip(TIERS, map(float, row)))}
            for item, row in zip(test["item_id"], probabilities)
        },
    }
    path.write_text(json.dumps(details, allow_nan=False), encoding="utf-8")


def business_floor(frame):
    mode = frame.get("fulfillment_mode", pd.Series("", index=frame.index)).fillna("").astype(str).str.strip()
    rows = frame.get("n_attr_rows", pd.Series("", index=frame.index)).fillna("").astype(str).str.strip()
    # Organizer fallback when the mode is missing. With both absent, retain approval.
    missing_mode = pd.to_numeric(rows, errors="coerce").ne(-1)
    return mode.eq("\u5168\u6258\u7ba1").where(mode.ne(""), missing_mode).to_numpy()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--variant", choices=("e002c-policy", "e001"), default="e002c-policy")
    parser.add_argument("--dashboard-details", type=Path)
    args = parser.parse_args()
    if args.dashboard_details and args.dashboard_details.resolve() == args.out.resolve():
        parser.error("Dashboard details and submission must use different files.")
    start = time.perf_counter()
    train, test = read_data(args.data_dir)
    if train.empty or test.empty or train.listing_batch.isna().any() or test.listing_batch.isna().any():
        raise ValueError("Train and target require nonempty chronological batches.")
    if train.listing_batch.max() >= test.listing_batch.min():
        raise ValueError("Training batches must precede the target batches.")
    x, xv = build_features(train, test)
    y = train.tier.map({tier: i for i, tier in enumerate(TIERS)})
    if set(y) != set(range(5)):
        raise ValueError("Training requires all five official tiers and no unknown labels.")
    allow, reject = load_costs(args.data_dir)
    config = {"classification": PARAMS}
    with threadpool_limits(limits=1):
        model = LGBMClassifier(**PARAMS).fit(x, y, categorical_feature=CATEGORICAL)
        probabilities = model.predict_proba(xv)
        if list(model.classes_) != list(range(5)) or not np.allclose(probabilities.sum(axis=1), 1):
            raise RuntimeError("Invalid tier probabilities.")
        if args.variant == "e002c-policy":
            params = {k: v for k, v in PARAMS.items() if k not in {"objective", "num_class"}}
            margin = (reject - allow)[y.to_numpy()]
            benefit = np.where(business_floor(train), -margin, margin)
            learner = LGBMRegressor(**params).fit(x, benefit, categorical_feature=CATEGORICAL)
            approved = np.logical_xor(business_floor(test), learner.predict(xv) > FROZEN_THRESHOLD)
            config.update(intervention_regression=params, intervention_threshold=FROZEN_THRESHOLD)
        else:
            approved = probabilities @ allow <= probabilities @ reject
    submission = pd.DataFrame({
        "item_id": test.item_id, "score": np.clip(probabilities @ GAIN / 15, 0, 1),
        "decision": np.where(approved, "\u653e\u884c", "\u9a73\u56de"),
    })
    submission.to_csv(args.out, index=False, encoding="utf-8", float_format="%.10f")
    if args.dashboard_details:
        write_details(args.dashboard_details, args.out, train, test, probabilities, args.variant, config)
    print(f"{args.variant}: {len(submission)} predictions in {time.perf_counter() - start:.2f} seconds")


if __name__ == "__main__":
    main()
