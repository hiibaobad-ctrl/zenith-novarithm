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

    tables = []
    for name, key in (("shop_hist_monthly.csv", "shop_id"), ("category_trend.csv", "cate_code")):
        path = root / name
        if path.is_file():
            table = pd.read_csv(path, low_memory=False).rename(columns={"batch": "listing_batch"})
            if not {key, "listing_batch"}.issubset(table.columns):
                raise ValueError(f"Missing join keys in {name}.")
            tables.append((table, key))

    assert train["item_id"].is_unique
    assert test["item_id"].is_unique
    assert not set(train["item_id"]) & set(test["item_id"])
    assert "tier" not in test.columns

    def attach_features(df):
        result = df
        for table, key in tables:
            if key in result:
                keys = [key, "listing_batch"]
                value_columns = [column for column in table if column not in result or column in keys]
                result = result.merge(table[value_columns], on=keys, how="left", validate="many_to_one")

        assert len(result) == len(df)
        assert result["item_id"].equals(df["item_id"])

        result["log_supply_count"] = np.log1p(
            pd.to_numeric(
                result.get("supply_count", pd.Series(np.nan, index=result.index)),
                errors="coerce"
            ).clip(lower=0)
        )

        return result

    return attach_features(train), attach_features(test)


def build_features(train, test):
    columns = CATEGORICAL + NUMERIC

    x_train = train.reindex(columns=columns).copy()
    x_test = test.reindex(columns=columns).copy()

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
