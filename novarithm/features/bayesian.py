import numpy as np
import pandas as pd

TIERS = ["S", "A", "B", "C", "D"]

GLOBAL_STRENGTH = 10.0
CONTEXT_STRENGTH = 20.0
CATEGORY_STRENGTH = 15.0
MERCHANT_STRENGTH = 5.0


def counts_by(df, keys):

    if df.empty:
        return {}

    table = (
        df.groupby(keys + ["tier"], dropna=False)
        .size()
        .unstack(fill_value=0)
        .reindex(columns=TIERS, fill_value=0)
    )

    return {
        key: row.to_numpy(dtype=float)
        for key, row in table.iterrows()
    }


def posterior(counts, prior, strength):

    return (
        counts + strength * prior
    ) / (
        counts.sum() + strength
    )


def normalize(df):

    result = df.copy()

    for col in [
        "shop_main_cate",
        "fulfillment_mode",
        "cate_code",
        "shop_id"
    ]:
        result[col] = (
            result[col]
            .fillna("__MISSING__")
            .astype(str)
        )

    return result


def build_bayesian_features(reference, target):

    reference = normalize(reference)
    target = normalize(target)

    output = []

    for batch in sorted(target["listing_batch"].unique()):

        history = reference.loc[
            reference["listing_batch"] < batch
        ]

        current = target.loc[
            target["listing_batch"] == batch
        ]

        global_counts = (
            history["tier"]
            .value_counts()
            .reindex(TIERS, fill_value=0)
            .to_numpy(dtype=float)
        )

        # Uniform seed prior.
        # No future tier labels enter this calculation.
        global_prior = posterior(
            global_counts,
            np.full(5, 0.2),
            GLOBAL_STRENGTH
        )

        context_counts = counts_by(
            history,
            ["shop_main_cate", "fulfillment_mode"]
        )

        category_counts = counts_by(
            history,
            ["cate_code"]
        )

        merchant_counts = counts_by(
            history,
            ["shop_id"]
        )

        zero = np.zeros(5, dtype=float)

        for idx, row in current.iterrows():

            context_key = (
                row["shop_main_cate"],
                row["fulfillment_mode"]
            )

            c_context = context_counts.get(
                context_key, zero
            )

            c_category = category_counts.get(
                row["cate_code"], zero
            )

            c_merchant = merchant_counts.get(
                row["shop_id"], zero
            )

            p_context = posterior(
                c_context,
                global_prior,
                CONTEXT_STRENGTH
            )

            p_category = posterior(
                c_category,
                p_context,
                CATEGORY_STRENGTH
            )

            p_merchant = posterior(
                c_merchant,
                p_context,
                MERCHANT_STRENGTH
            )

            record = {
                "index": idx,
                "bayes_context_n": c_context.sum(),
                "bayes_category_n": c_category.sum(),
                "bayes_merchant_n": c_merchant.sum(),
                "bayes_merchant_reliability": (
                    c_merchant.sum()
                    / (
                        c_merchant.sum()
                        + MERCHANT_STRENGTH
                    )
                ),
                "bayes_category_reliability": (
                    c_category.sum()
                    / (
                        c_category.sum()
                        + CATEGORY_STRENGTH
                    )
                )
            }

            for k, tier in enumerate(TIERS):

                record[f"bayes_context_{tier}"] = (
                    p_context[k]
                )

                record[f"bayes_category_{tier}"] = (
                    p_category[k]
                )

                record[f"bayes_merchant_{tier}"] = (
                    p_merchant[k]
                )

            record["bayes_merchant_entropy"] = (
                -np.sum(
                    p_merchant
                    * np.log(
                        np.clip(
                            p_merchant,
                            1e-12,
                            1
                        )
                    )
                ) / np.log(5)
            )

            output.append(record)

    result = (
        pd.DataFrame(output)
        .set_index("index")
        .reindex(target.index)
    )

    assert len(result) == len(target)
    assert np.isfinite(result.to_numpy()).all()

    return result
