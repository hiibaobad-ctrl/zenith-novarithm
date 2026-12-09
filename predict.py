import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--dashboard-details", type=Path)
    args = parser.parse_args()
    if args.dashboard_details and args.dashboard_details.resolve() == Path(args.out).resolve():
        parser.error("Dashboard details and submission must use different files.")

    start = time.perf_counter()
    root = Path(args.data_dir)

    print("\n========== E001: STRUCTURED LIGHTGBM ==========")

    train, test = read_data(root)
    x_train, x_test = build_features(train, test)

    tier_map = {tier: i for i, tier in enumerate(TIERS)}
    y = train["tier"].map(tier_map)

    assert y.notna().all()
    assert set(y) == set(range(5))

    print("Training rows:", len(train))
    print("Prediction rows:", len(test))
    print("Features:", len(x_train.columns))
    print("Categorical features:", len(CATEGORICAL))

    model = LGBMClassifier(
        objective="multiclass",
        num_class=5,
        n_estimators=300,
        learning_rate=0.04,
        num_leaves=31,
        max_depth=6,
        min_child_samples=50,
        reg_alpha=0.5,
        reg_lambda=2.0,
        random_state=42,
        n_jobs=1,
        deterministic=True,
        force_col_wise=True,
        verbosity=-1
    )

    model.fit(
        x_train,
        y,
        categorical_feature=CATEGORICAL
    )

    probabilities = model.predict_proba(x_test)

    assert list(model.classes_) == list(range(5))
    assert probabilities.shape == (len(test), 5)
    assert np.isfinite(probabilities).all()
    assert np.allclose(probabilities.sum(axis=1), 1.0)

    # Ranking objective
    score = np.clip(probabilities @ GAIN / 15.0, 0, 1)

    # Independent cost-sensitive decision objective
    cost_allow, cost_reject = load_costs(root)

    loss_allow = probabilities @ cost_allow
    loss_reject = probabilities @ cost_reject

    decision = np.where(
        loss_allow <= loss_reject,
        "\u653e\u884c",
        "\u9a73\u56de"
    )

    submission = pd.DataFrame({
        "item_id": test["item_id"],
        "score": score,
        "decision": decision
    })

    submission.to_csv(
        args.out,
        index=False,
        encoding="utf-8",
        float_format="%.10f"
    )

    if args.dashboard_details:
        write_details(args.dashboard_details, args.out, train, test, probabilities, "e001",
                      model.get_params())
    print("\nMean predicted tier probabilities:")
    for tier, value in zip(TIERS, probabilities.mean(axis=0)):
        print(f"{tier}: {value:.4f}")

    print("\nDecision distribution:")
    print(submission["decision"].value_counts())

    importance = pd.Series(
        model.booster_.feature_importance(
            importance_type="gain"
        ),
        index=x_train.columns
    ).sort_values(ascending=False)

    print("\nTop 12 features by model gain:")
    print(importance.head(12).round(2).to_string())

    print("\nUnique ranking scores:", submission["score"].nunique())
    print("Runtime seconds:", round(time.perf_counter() - start, 2))
    print("Output:", args.out)


if __name__ == "__main__":
    main()
