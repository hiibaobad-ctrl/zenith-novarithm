import argparse
import time

import numpy as np
import pandas as pd

from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits

from novarithm.features.structured import (
    read_data, build_features, CATEGORICAL
)

from novarithm.features.text import (
    build_text_features
)

from experiments.e002_direct_decision import (
    TIERS, PARAMS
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
    print("E004 - PRODUCT ATTRIBUTE INTELLIGENCE")
    print("=" * 75)

    for batch in ["B03", "B04"]:

        tr = train.loc[
            train["listing_batch"] < batch
        ].reset_index(drop=True)

        va = train.loc[
            train["listing_batch"] == batch
        ].reset_index(drop=True)

        y = tr["tier"].map(mapping).to_numpy()
        yv = va["tier"].map(mapping).to_numpy()

        cold = ~va["shop_id"].isin(
            tr["shop_id"]
        ).to_numpy()

        x, xv = build_features(tr, va)

        (
            text_train,
            text_val,
            sparse_train,
            sparse_val,
            diagnostics
        ) = build_text_features(tr, va)

        available = text_val["text_available"].eq(1).to_numpy()
        available_train = text_train["text_available"].eq(1).to_numpy()

        # Model 1: Structured reference

        structured = LGBMClassifier(
            objective="multiclass",
            num_class=5,
            **PARAMS
        )

        structured.fit(
            x, y,
            categorical_feature=CATEGORICAL
        )

        p_structured = structured.predict_proba(xv)

        # Model 2: Text specialist

        text_model = LogisticRegression(
            C=1.0,
            max_iter=500,
            random_state=42
        )

        text_model.fit(
            sparse_train[available_train],
            y[available_train]
        )

        p_text = text_model.predict_proba(sparse_val)

        assert list(text_model.classes_) == list(range(5))

        # Model 3: Integrated representation

        x_combined = pd.concat(
            [x, text_train],
            axis=1
        )

        xv_combined = pd.concat(
            [xv, text_val],
            axis=1
        )

        integrated = LGBMClassifier(
            objective="multiclass",
            num_class=5,
            **PARAMS
        )

        integrated.fit(
            x_combined,
            y,
            categorical_feature=CATEGORICAL
        )

        p_integrated = integrated.predict_proba(xv_combined)

        # Model 4: Availability-aware fixed fusion.
        # Text evidence contributes only when available.

        p_fusion = p_structured.copy()

        p_fusion[available] = (
            0.75 * p_structured[available]
            + 0.25 * p_text[available]
        )

        methods = {
            "Structured": p_structured,
            "Integrated SVD": p_integrated,
            "Available-text fusion": p_fusion
        }

        print(f"\n===== VALIDATION {batch} =====")
        print("Training rows:", len(tr))
        print("Validation rows:", len(va))
        print("Text available:", round(available.mean(), 4))
        print("Vocabulary:", diagnostics["vocabulary_size"])
        print("SVD dimensions:", diagnostics["dimensions"])
        print(
            "Explained variance:",
            round(diagnostics["explained_variance"], 4)
        )

        for name, probabilities in methods.items():

            assert np.isfinite(probabilities).all()
            assert np.allclose(
                probabilities.sum(axis=1),
                1.0
            )

            scores = probabilities @ GAIN

            strat, cold_score, combined = evaluate_ranking(
                va, yv, scores, cold
            )

            true_probability = probabilities[
                np.arange(len(yv)), yv
            ]

            logloss = -np.log(
                np.clip(true_probability, 1e-12, 1)
            ).mean()

            print(
                f"{name:24s} | "
                f"Strat={strat:.4f} | "
                f"Cold={cold_score:.4f} | "
                f"Rank={combined:.4f} | "
                f"LogLoss={logloss:.4f}"
            )

            for label, mask in [
                ("Text available", available),
                ("Text unavailable", ~available)
            ]:
                if not mask.any():
                    continue

                group = va.loc[mask]

                s, c, r = evaluate_ranking(
                    group,
                    yv[mask],
                    scores[mask],
                    cold[mask]
                )

                print(
                    f"  {label:18s} | "
                    f"N={mask.sum():4d} | "
                    f"Ranking={r:.4f}"
                )

            results.append(
                (batch, name, combined, logloss)
            )

    print("\n===== MEAN ACROSS FOLDS =====")

    for name in methods:
        rows = [
            r for r in results
            if r[1] == name
        ]

        print(
            f"{name:24s} | "
            f"Rank={np.mean([r[2] for r in rows]):.4f} | "
            f"LogLoss={np.mean([r[3] for r in rows]):.4f}"
        )

    print(
        "\nRuntime seconds:",
        round(time.perf_counter() - start, 2)
    )

    print("E004 COMPLETE")


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
