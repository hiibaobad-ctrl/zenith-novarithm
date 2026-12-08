import argparse
import time

import numpy as np
import pandas as pd

from lightgbm import LGBMClassifier

from novarithm.features.structured import (
    read_data, build_features, CATEGORICAL
)

from novarithm.features.bayesian import (
    build_bayesian_features
)

from experiments.e002_direct_decision import (
    TIERS, PARAMS, ADVANTAGE, loss
)

from experiments.e003_specialized_ranking import (
    GAIN, evaluate_ranking
)


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    args = parser.parse_args()

    start = time.perf_counter()

    train, _ = read_data(args.data_dir)

    mapping = {
        tier: i for i, tier in enumerate(TIERS)
    }

    results = []

    print("=" * 75)
    print("E005 - HIERARCHICAL BAYESIAN EVIDENCE TRANSFER")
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

        cold = ~va["shop_id"].isin(
            tr["shop_id"]
        ).to_numpy()

        bayes_train = build_bayesian_features(
            tr, tr
        )

        bayes_val = build_bayesian_features(
            tr, va
        )

        assert (
            bayes_val.loc[
                cold,
                "bayes_merchant_n"
            ] == 0
        ).all()

        assert (
            bayes_train.loc[
                tr["listing_batch"] == "B01",
                "bayes_merchant_n"
            ] == 0
        ).all()

        xb = pd.concat(
            [x, bayes_train],
            axis=1
        )

        xbv = pd.concat(
            [xv, bayes_val],
            axis=1
        )

        methods = {
            "Structured": (x, xv),
            "Structured + Bayes": (xb, xbv)
        }

        print(f"\n===== VALIDATION {batch} =====")

        print("Training:", len(tr))
        print("Validation:", len(va))
        print("Cold-start:", cold.sum())
        print("Bayesian features:", bayes_train.shape[1])

        for name, (features, validation) in methods.items():

            model = LGBMClassifier(
                objective="multiclass",
                num_class=5,
                **PARAMS
            )

            model.fit(
                features,
                y,
                categorical_feature=CATEGORICAL
            )

            assert list(model.classes_) == list(range(5))

            probabilities = model.predict_proba(
                validation
            )

            scores = probabilities @ GAIN

            strat, cold_ndcg, combined = (
                evaluate_ranking(
                    va, yv, scores, cold
                )
            )

            logloss = -np.log(
                np.clip(
                    probabilities[
                        np.arange(len(yv)),
                        yv
                    ],
                    1e-12,
                    1
                )
            ).mean()

            decision = (
                probabilities @ ADVANTAGE >= 0
            )

            economic_loss = loss(
                yv, decision
            )

            print(
                f"{name:22s} | "
                f"Strat={strat:.4f} | "
                f"Cold={cold_ndcg:.4f} | "
                f"Rank={combined:.4f} | "
                f"LogLoss={logloss:.4f} | "
                f"Cost={economic_loss:.4f}"
            )

            for label, mask in [
                ("Unseen", cold),
                (
                    "Sparse 1-2",
                    bayes_val["bayes_merchant_n"]
                    .between(1, 2)
                    .to_numpy()
                ),
                (
                    "History 3+",
                    bayes_val["bayes_merchant_n"]
                    .ge(3)
                    .to_numpy()
                )
            ]:

                if not mask.any():
                    continue

                subgroup_logloss = -np.log(
                    np.clip(
                        probabilities[
                            np.arange(len(yv)),
                            yv
                        ][mask],
                        1e-12,
                        1
                    )
                ).mean()

                print(
                    f"  {label:15s} | "
                    f"N={mask.sum():4d} | "
                    f"LogLoss={subgroup_logloss:.4f} | "
                    f"Cost={loss(yv[mask], decision[mask]):.4f}"
                )

            results.append(
                (
                    batch,
                    name,
                    combined,
                    cold_ndcg,
                    logloss,
                    economic_loss
                )
            )

    print("\n===== MEAN ACROSS FOLDS =====")

    for name in methods:

        rows = [
            r for r in results
            if r[1] == name
        ]

        print(
            f"{name:22s} | "
            f"Rank={np.mean([r[2] for r in rows]):.4f} | "
            f"Cold={np.mean([r[3] for r in rows]):.4f} | "
            f"LogLoss={np.mean([r[4] for r in rows]):.4f} | "
            f"Cost={np.mean([r[5] for r in rows]):.4f}"
        )

    print(
        "\nRuntime seconds:",
        round(time.perf_counter() - start, 2)
    )

    print("E005 COMPLETE")


if __name__ == "__main__":
    main()
