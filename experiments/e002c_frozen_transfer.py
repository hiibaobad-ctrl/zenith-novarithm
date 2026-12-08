import argparse
import time
import numpy as np
import pandas as pd

from lightgbm import LGBMClassifier, LGBMRegressor

from novarithm.features.structured import (
    read_data, build_features, CATEGORICAL
)

from experiments.e002_direct_decision import (
    TIERS, ALLOW, REJECT, ADVANTAGE, PARAMS, loss
)

from experiments.e002b_policy_intervention import (
    business_policy, intervention_target
)

FROZEN_THRESHOLD = 0.75


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--truth", required=True)
    args = parser.parse_args()

    start = time.perf_counter()

    train, test = read_data(args.data_dir)
    x, xv = build_features(train, test)

    mapping = {t: i for i, t in enumerate(TIERS)}
    y = train["tier"].map(mapping).to_numpy()

    policy_train = business_policy(train)
    policy_test = business_policy(test)

    classifier = LGBMClassifier(
        objective="multiclass",
        num_class=5,
        **PARAMS
    )

    classifier.fit(
        x, y,
        categorical_feature=CATEGORICAL
    )

    assert list(classifier.classes_) == list(range(5))

    p = classifier.predict_proba(xv)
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

    intervention = LGBMRegressor(
        objective="regression",
        **PARAMS
    )

    intervention.fit(
        x,
        intervention_target(y, policy_train),
        categorical_feature=CATEGORICAL
    )

    benefit = intervention.predict(xv)

    methods = {
        "Business floor": policy_test,
        "Probability": probability_margin >= 0,
        "Direct regression": direct_margin >= 0,
        "Frozen policy-aware": np.logical_xor(
            policy_test,
            benefit > FROZEN_THRESHOLD
        )
    }

    # Predictions are frozen before loading evaluation labels.
    truth = pd.read_csv(args.truth)

    assert truth["item_id"].is_unique
    assert set(truth["item_id"]) == set(test["item_id"])

    labels = truth.set_index("item_id")["tier"]
    yv = test["item_id"].map(labels).map(mapping).to_numpy()

    assert np.isfinite(yv).all()
    yv = yv.astype(int)

    cold = ~test["shop_id"].isin(
        train["shop_id"]
    ).to_numpy()

    history = pd.to_numeric(
        test["cum_sku"],
        errors="coerce"
    ).to_numpy()

    floor_loss = loss(yv, policy_test)
    oracle = np.minimum(ALLOW[yv], REJECT[yv]).mean()

    print("=" * 80)
    print("E002-C - FROZEN POLICY TRANSFER TO B05")
    print("=" * 80)

    print("Frozen threshold:", FROZEN_THRESHOLD)
    print("Training rows:", len(train))
    print("Validation rows:", len(test))
    print("Cold-start rows:", cold.sum())

    for name, decision in methods.items():

        current = loss(yv, decision)

        score = max(
            0.0,
            (floor_loss - current) /
            max(floor_loss - oracle, 1e-9)
        )

        changed = decision != policy_test

        print(f"\n--- {name} ---")
        print("Loss:", round(current, 6))
        print("Decision score:", round(score, 6))
        print("Override rate:", round(changed.mean(), 6))

        print(
            "Missed S/A:",
            int((np.isin(yv, [0, 1]) & ~decision).sum())
        )

        groups = {
            "Unseen merchants": cold,
            "Seen merchants": ~cold,
            "Zero history": history == 0,
            "Sparse history 1-2": (
                (history >= 1) & (history <= 2)
            ),
            "History 3+": history >= 3
        }

        for group, mask in groups.items():
            if mask.any():
                base = loss(yv[mask], policy_test[mask])
                actual = loss(yv[mask], decision[mask])

                print(
                    f"{group:22s} | "
                    f"N={mask.sum():4d} | "
                    f"Loss={actual:.4f} | "
                    f"Floor={base:.4f} | "
                    f"Delta={base-actual:+.4f}"
                )

        realized = (
            np.where(policy_test, ALLOW[yv], REJECT[yv])
            -
            np.where(decision, ALLOW[yv], REJECT[yv])
        )

        if changed.any():
            print(
                "Beneficial overrides:",
                round((realized[changed] > 0).mean(), 4)
            )
            print(
                "Harmful overrides:",
                round((realized[changed] < 0).mean(), 4)
            )

        # Preserve E001 ranking when comparing decision systems.
        ranking_component = 0.3710

        estimated_objective = (
            0.6 * ranking_component + 0.4 * score
        )

        print(
            "Combined objective (rounded estimate):",
            round(estimated_objective, 6)
        )

    print(
        "\nRuntime seconds:",
        round(time.perf_counter() - start, 2)
    )


if __name__ == "__main__":
    main()
