import argparse
import time

import numpy as np
from lightgbm import LGBMClassifier, LGBMRegressor

from novarithm.features.structured import (
    read_data, build_features, CATEGORICAL
)

from experiments.e002_direct_decision import (
    TIERS, ALLOW, REJECT, ADVANTAGE, PARAMS, loss
)

THRESHOLDS = [0.0, 0.25, 0.50, 0.75, 1.0]


def business_policy(df):
    return df["fulfillment_mode"].eq(
        "\u5168\u6258\u7ba1"
    ).to_numpy()


def intervention_target(y, policy):
    return np.where(
        policy,
        ALLOW[y] - REJECT[y],
        REJECT[y] - ALLOW[y]
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    args = parser.parse_args()

    start = time.perf_counter()

    train, _ = read_data(args.data_dir)
    mapping = {t: i for i, t in enumerate(TIERS)}

    results = []

    print("=" * 80)
    print("E002-B - POLICY-AWARE ECONOMIC INTELLIGENCE")
    print("=" * 80)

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

        policy_train = business_policy(tr)
        policy_val = business_policy(va)

        cold = ~va["shop_id"].isin(
            tr["shop_id"]
        ).to_numpy()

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

        direct = LGBMRegressor(
            objective="regression",
            **PARAMS
        )

        direct.fit(
            x, ADVANTAGE[y],
            categorical_feature=CATEGORICAL
        )

        direct_margin = direct.predict(xv)

        z = intervention_target(y, policy_train)

        intervention = LGBMRegressor(
            objective="regression",
            **PARAMS
        )

        intervention.fit(
            x, z,
            categorical_feature=CATEGORICAL
        )

        benefit = intervention.predict(xv)

        methods = {
            "Business floor": policy_val,
            "Probability": probability_margin >= 0,
            "Direct regression": direct_margin >= 0
        }

        for threshold in THRESHOLDS:

            override = benefit > threshold

            methods[f"Policy-aware {threshold:.2f}"] = (
                np.logical_xor(policy_val, override)
            )

        floor_loss = loss(yv, policy_val)
        oracle = np.minimum(
            ALLOW[yv], REJECT[yv]
        ).mean()

        print(f"\n===== VALIDATION {batch} =====")
        print("Training:", len(tr))
        print("Validation:", len(va))
        print("Cold-start:", cold.sum())

        for name, decision in methods.items():

            current_loss = loss(yv, decision)

            changed = decision != policy_val

            realized_benefit = (
                np.where(
                    policy_val,
                    ALLOW[yv],
                    REJECT[yv]
                )
                -
                np.where(
                    decision,
                    ALLOW[yv],
                    REJECT[yv]
                )
            )

            beneficial = (
                (realized_benefit[changed] > 0).mean()
                if changed.any() else 0.0
            )

            harmful = (
                (realized_benefit[changed] < 0).mean()
                if changed.any() else 0.0
            )

            decision_score = max(
                0.0,
                (floor_loss - current_loss) /
                max(floor_loss - oracle, 1e-9)
            )

            cold_loss = (
                loss(yv[cold], decision[cold])
                if cold.any() else float("nan")
            )

            missed_hot = (
                np.isin(yv, [0, 1]) & ~decision
            ).sum()

            print(
                f"{name:20s} | "
                f"Loss={current_loss:.4f} | "
                f"Score={decision_score:.4f} | "
                f"Cold={cold_loss:.4f} | "
                f"Overrides={changed.mean():.2%} | "
                f"Beneficial={beneficial:.2%} | "
                f"Harmful={harmful:.2%} | "
                f"Missed S/A={missed_hot}"
            )

            results.append({
                "batch": batch,
                "method": name,
                "loss": current_loss,
                "score": decision_score,
                "override": changed.mean(),
                "cold_loss": cold_loss
            })

    print("\n===== MEAN ACROSS FOLDS =====")

    summary = []

    for name in methods:

        rows = [
            r for r in results
            if r["method"] == name
        ]

        mean_loss = np.mean([
            r["loss"] for r in rows
        ])

        mean_score = np.mean([
            r["score"] for r in rows
        ])

        mean_override = np.mean([
            r["override"] for r in rows
        ])

        summary.append(
            (name, mean_loss, mean_score, mean_override)
        )

    for name, ml, ms, mo in sorted(
        summary, key=lambda r: r[1]
    ):
        print(
            f"{name:20s} | "
            f"Loss={ml:.4f} | "
            f"Score={ms:.4f} | "
            f"Overrides={mo:.2%}"
        )

    print(
        "\nRuntime seconds:",
        round(time.perf_counter() - start, 2)
    )


if __name__ == "__main__":
    main()
