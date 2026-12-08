import argparse
import time
import numpy as np
from lightgbm import LGBMClassifier, LGBMRegressor

from novarithm.features.structured import (
    read_data, build_features, CATEGORICAL
)

TIERS = ["S", "A", "B", "C", "D"]

ALLOW = np.array([0, 0, 2, 3, 4])
REJECT = np.array([12, 8, 2, 0, 0])
ADVANTAGE = REJECT - ALLOW

PARAMS = dict(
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


def loss(y, allow):
    return np.where(
        allow, ALLOW[y], REJECT[y]
    ).mean()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    args = parser.parse_args()

    start = time.perf_counter()

    train, _ = read_data(args.data_dir)
    mapping = {t: i for i, t in enumerate(TIERS)}
    results = []

    print("=" * 75)
    print("E002 - DIRECT ECONOMIC DECISION LEARNING")
    print("=" * 75)

    for batch in ["B03", "B04"]:
        tr = train.loc[
            train["listing_batch"] < batch
        ].reset_index(drop=True)

        va = train.loc[
            train["listing_batch"] == batch
        ].reset_index(drop=True)

        x, xv = build_features(tr, va)

        y = tr["tier"].map(mapping).to_numpy()
        yv = va["tier"].map(mapping).to_numpy()

        assert set(y) == set(range(5))

        classifier = LGBMClassifier(
            objective="multiclass",
            num_class=5,
            **PARAMS
        )

        classifier.fit(
            x, y,
            categorical_feature=CATEGORICAL
        )

        p = classifier.predict_proba(xv)

        assert list(classifier.classes_) == list(range(5))

        probability_margin = p @ ADVANTAGE

        regressor = LGBMRegressor(
            objective="regression",
            **PARAMS
        )

        regressor.fit(
            x, ADVANTAGE[y],
            categorical_feature=CATEGORICAL
        )

        direct_margin = regressor.predict(xv)

        floor = va["fulfillment_mode"].eq(
            "\u5168\u6258\u7ba1"
        ).to_numpy()

        cold = ~va["shop_id"].isin(
            tr["shop_id"]
        ).to_numpy()

        methods = {
            "Business floor": floor,
            "Probability": probability_margin >= 0,
            "Direct regression": direct_margin >= 0,
            "Equal fusion": (
                probability_margin + direct_margin
            ) >= 0
        }

        floor_loss = loss(yv, floor)
        oracle = np.minimum(
            ALLOW[yv], REJECT[yv]
        ).mean()

        print(f"\n===== VALIDATION {batch} =====")
        print("Training:", len(tr))
        print("Validation:", len(va))
        print("Cold-start:", cold.sum())
        print("Business floor loss:", round(floor_loss, 4))
        print("Oracle loss:", round(oracle, 4))

        for name, decision in methods.items():

            current = loss(yv, decision)

            normalized = max(
                0.0,
                (floor_loss - current) /
                max(floor_loss - oracle, 1e-9)
            )

            cold_loss = (
                loss(yv[cold], decision[cold])
                if cold.any() else float("nan")
            )

            reduction = (
                (floor_loss - current) / floor_loss
            ) * 100

            print(
                f"{name:20s} | "
                f"Loss={current:.4f} | "
                f"Decision score={normalized:.4f} | "
                f"Cold loss={cold_loss:.4f} | "
                f"Reduction={reduction:+.2f}% | "
                f"Allow rate={decision.mean():.4f}"
            )

            results.append(
                (batch, name, current, normalized)
            )

    print("\n===== MEAN ACROSS FOLDS =====")

    for name in methods:
        rows = [r for r in results if r[1] == name]

        print(
            f"{name:20s} | "
            f"Loss={np.mean([r[2] for r in rows]):.4f} | "
            f"Decision score={np.mean([r[3] for r in rows]):.4f}"
        )

    print(
        "\nRuntime seconds:",
        round(time.perf_counter() - start, 2)
    )

    print("E002 COMPLETE")


if __name__ == "__main__":
    main()
