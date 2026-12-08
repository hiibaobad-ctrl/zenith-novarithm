from pathlib import Path

import numpy as np
import pandas as pd


CATEGORICAL = [
    "cate_code",
    "cate_group",
    "shop_main_cate",
    "supplier_region",
    "fulfillment_mode",
    "supplier_layer",
    "shop_level",
    "score_band",
    "onsale_band",
    "follow_band",
    "hit_rate_band",
]

NUMERIC = [
    "price",
    "has_price_ref",
    "n_attr_rows",
    "n_attr_types",
    "is_complete",
    "is_old_shop",
    "is_fashion_shop",
    "is_quality_shop",
    "is_potential_shop",
    "is_mid_price_shop",
    "cum_sku",
    "gmv_band",
    "demand_index",
    "log_supply_count",
]


def read_data(data_dir):
    root = Path(data_dir)

    train = pd.read_csv(root / "train.csv", low_memory=False)
    test = pd.read_csv(root / "test.csv", low_memory=False)

    history = pd.read_csv(
        root / "shop_hist_monthly.csv",
        low_memory=False
    )

    trend = pd.read_csv(
        root / "category_trend.csv",
        low_memory=False
    )

    assert train["item_id"].is_unique
    assert test["item_id"].is_unique
    assert not set(train["item_id"]) & set(test["item_id"])
    assert "tier" not in test.columns

    history = history.rename(columns={"batch": "listing_batch"})
    trend = trend.rename(columns={"batch": "listing_batch"})

    def attach_features(df):
        result = df.merge(
            history,
            on=["shop_id", "listing_batch"],
            how="left",
            validate="many_to_one"
        )

        result = result.merge(
            trend,
            on=["cate_code", "listing_batch"],
            how="left",
            validate="many_to_one"
        )

        assert len(result) == len(df)
        assert result["item_id"].equals(df["item_id"])

        result["log_supply_count"] = np.log1p(
            pd.to_numeric(
                result["supply_count"],
                errors="coerce"
            ).clip(lower=0)
        )

        return result

    return attach_features(train), attach_features(test)


def build_features(train, test):
    columns = CATEGORICAL + NUMERIC

    x_train = train[columns].copy()
    x_test = test[columns].copy()

    for col in CATEGORICAL:
        a = x_train[col].fillna("__MISSING__").astype(str)
        b = x_test[col].fillna("__MISSING__").astype(str)

        categories = sorted(a.unique())

        x_train[col] = pd.Categorical(a, categories=categories)
        x_test[col] = pd.Categorical(b, categories=categories)

    for col in NUMERIC:
        x_train[col] = pd.to_numeric(
            x_train[col], errors="coerce"
        )
        x_test[col] = pd.to_numeric(
            x_test[col], errors="coerce"
        )

    return x_train, x_test
