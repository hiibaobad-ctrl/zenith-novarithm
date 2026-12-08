import argparse
import time
import numpy as np

from lightgbm import (
    LGBMClassifier,
    LGBMRegressor,
    LGBMRanker
)

from novarithm.features.structured import (
    read_data,
    build_features,
    CATEGORICAL
)

from experiments.e002_direct_decision import (
    TIERS, PARAMS
)

GAIN = np.array([15, 7, 3, 1, 0], dtype=float)


def adjusted_ndcg(gains, scores, ids, k=100):

    gains = np.asarray(gains, dtype=float)
    scores = np.asarray(scores, dtype=float)
    ids = np.asarray(ids, dtype=str)

    k = min(k, len(gains))

    if k == 0 or np.unique(gains).size < 2:
        return np.nan

    discount = 1.0 / np.log2(
        np.arange(2, k + 2)
    )

    order = np.lexsort((ids, -scores))

    dcg = np.sum(
        gains[order[:k]] * discount
    )

    ideal = np.sum(
        np.sort(gains)[::-1][:k] * discount
    )

    random_dcg = gains.mean() * discount.sum()

    if ideal <= random_dcg + 1e-12:
        return np.nan

    return (dcg - random_dcg) / (
        ideal - random_dcg
    )


def evaluate_ranking(df, y, scores, cold):

    groups = (
        df["shop_main_cate"]
        .fillna("ALL")
        .astype(str)
        .str.strip()
        .replace("", "ALL")
    )

    counts = groups.value_counts()

    groups = groups.where(
        groups.map(counts) >= 20,
        "__OTHER__"
    ).to_numpy()

    gains = GAIN[y]
    ids = df["item_id"].to_numpy()

    values = []

    for group in sorted(set(groups)):

        mask = groups == group

        result = adjusted_ndcg(
            gains[mask],
            scores[mask],
            ids[mask]
        )

        if np.isfinite(result):
            values.append(result)

    stratified = np.mean(values)

    cold_score = adjusted_ndcg(
        gains[cold],
        scores[cold],
        ids[cold]
    )

    combined = (
        0.8 * stratified + 0.2 * cold_score
        if np.isfinite(cold_score)
        else stratified
    )

    return stratified, cold_score, combined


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
    print("E003 - OBJECTIVE-SPECIALIZED RANKING")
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

        # Method 1: multiclass expected gain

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
        score_class = p @ GAIN

        # Method 2: directly learn expected gain

        regressor = LGBMRegressor(
            objective="regression",
            **PARAMS
        )

        regressor.fit(
            x,
            GAIN[y],
            categorical_feature=CATEGORICAL
        )

        score_reg = regressor.predict(xv)

        # Method 3: category-aware LambdaMART.
        # Each batch/category forms one ranking query.

        query = (
            tr["listing_batch"].astype(str)
            + "|"
            + tr["shop_main_cate"]
                .fillna("ALL")
                .astype(str)
                .str.strip()
                .replace("", "ALL")
        ).to_numpy()

        order = np.argsort(
            query,
            kind="stable"
        )

        _, group_sizes = np.unique(
            query[order],
            return_counts=True
        )

        assert group_sizes.sum() == len(tr)

        ranker = LGBMRanker(
            objective="lambdarank",
            label_gain=[0, 1, 3, 7, 15],
            lambdarank_truncation_level=110,
            **PARAMS
        )

        ranker.fit(
            x.iloc[order],
            (4 - y)[order],
            group=group_sizes.tolist(),
            categorical_feature=CATEGORICAL
        )

        score_rank = ranker.predict(xv)

        methods = {
            "Multiclass gain": score_class,
            "Gain regression": score_reg,
            "LambdaMART": score_rank
        }

        print(f"\n===== VALIDATION {batch} =====")
        print("Training rows:", len(tr))
        print("Validation rows:", len(va))
        print("Cold-start rows:", cold.sum())
        print("Ranking query groups:", len(group_sizes))

        for name, scores in methods.items():

            assert np.isfinite(scores).all()

            strat, cold_ndcg, combined = evaluate_ranking(
                va, yv, scores, cold
            )

            print(
                f"{name:20s} | "
                f"Stratified={strat:+.4f} | "
                f"Cold={cold_ndcg:+.4f} | "
                f"Combined={combined:+.4f}"
            )

            results.append(
                (batch, name, strat, cold_ndcg, combined)
            )

    print("\n===== MEAN ACROSS FOLDS =====")

    for name in methods:

        rows = [
            row for row in results
            if row[1] == name
        ]

        print(
            f"{name:20s} | "
            f"Stratified={np.mean([r[2] for r in rows]):+.4f} | "
            f"Cold={np.mean([r[3] for r in rows]):+.4f} | "
            f"Combined={np.mean([r[4] for r in rows]):+.4f}"
        )

    print(
        "\nRuntime seconds:",
        round(time.perf_counter() - start, 2)
    )

    print("E003 COMPLETE")


if __name__ == "__main__":
    main()
