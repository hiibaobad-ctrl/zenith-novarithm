import argparse
from pathlib import Path
import pandas as pd

FILES = [
    "train.csv",
    "test.csv",
    "shop.csv",
    "shop_hist_monthly.csv",
    "category_trend.csv",
    "baseline_scores.csv",
    "cost_matrix.csv",
]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    args = parser.parse_args()

    root = Path(args.data_dir)
    tables = {}

    print("\n========== E000-B: SCHEMA AUDIT ==========")

    for name in FILES:
        path = root / name
        if not path.exists():
            print(f"\n[NOT PRESENT] {name}")
            continue

        df = pd.read_csv(path, low_memory=False)
        tables[name] = df

        print(f"\n--- {name} ---")
        print("Rows:", len(df))
        print("Columns:", len(df.columns))
        print("Fields:", ", ".join(df.columns))

        missing = (
            df.isna().mean().mul(100).round(1)
            .sort_values(ascending=False)
        )
        print("Highest missingness (%):")
        print(missing.head(8).to_dict())

        if "tier" in df.columns:
            print("Target distribution:")
            print(df["tier"].value_counts().sort_index().to_dict())

        if "listing_batch" in df.columns:
            print("Listing batches:")
            print(df["listing_batch"].value_counts().sort_index().to_dict())

        if "attr_vals" in df.columns:
            text = df["attr_vals"].fillna("").astype(str)
            print("Empty attribute rate:", round(text.eq("").mean(), 4))
            print("Median attribute length:", int(text.str.len().median()))

    print("\n========== KEY UNIQUENESS ==========")

    checks = [
        ("shop.csv", ["shop_id"]),
        ("shop_hist_monthly.csv", ["shop_id", "batch"]),
        ("category_trend.csv", ["cate_code", "batch"]),
        ("baseline_scores.csv", ["item_id"]),
    ]

    for name, keys in checks:
        if name in tables:
            df = tables[name]
            print(
                name,
                "duplicate keys:",
                int(df.duplicated(keys).sum())
            )

    print("\n========== TEMPORAL JOIN AUDIT ==========")

    shop = tables.get("shop.csv")
    hist = tables.get("shop_hist_monthly.csv")
    trend = tables.get("category_trend.csv")

    for name in ["train.csv", "test.csv"]:
        if name not in tables:
            continue

        main = tables[name].copy()
        print(f"\n{name}")

        if shop is not None:
            merged = main[["shop_id"]].merge(
                shop[["shop_id"]],
                on="shop_id",
                how="left",
                indicator=True
            )
            print(
                "Shop join coverage:",
                round((merged["_merge"] == "both").mean(), 4)
            )

        if hist is not None:
            h = hist.rename(columns={"batch": "listing_batch"})
            merged = main[["shop_id", "listing_batch"]].merge(
                h[["shop_id", "listing_batch"]],
                on=["shop_id", "listing_batch"],
                how="left",
                indicator=True,
                validate="many_to_one"
            )
            print(
                "Historical snapshot coverage:",
                round((merged["_merge"] == "both").mean(), 4)
            )

        if trend is not None:
            t = trend.rename(columns={"batch": "listing_batch"})
            merged = main[["cate_code", "listing_batch"]].merge(
                t[["cate_code", "listing_batch"]],
                on=["cate_code", "listing_batch"],
                how="left",
                indicator=True,
                validate="many_to_one"
            )
            print(
                "Category trend coverage:",
                round((merged["_merge"] == "both").mean(), 4)
            )

    print("\n========== DATA CONSISTENCY ==========")

    for name in ["train.csv", "test.csv"]:
        if name not in tables:
            continue

        df = tables[name]

        if {"price", "has_price_ref"}.issubset(df.columns):
            price_missing = df["price"].isna()
            ref_zero = df["has_price_ref"].astype(str).eq("0")
            print(
                name,
                "price/ref mismatch:",
                int((price_missing != ref_zero).sum())
            )

        if {"attr_vals", "n_attr_rows"}.issubset(df.columns):
            text_empty = (
                df["attr_vals"].fillna("").astype(str).eq("")
            )
            rows_missing = (
                pd.to_numeric(df["n_attr_rows"], errors="coerce") == -1
            )
            print(
                name,
                "attribute missingness mismatch:",
                int((text_empty != rows_missing).sum())
            )

    print("\n========== AUDIT COMPLETE ==========")
    print("No product-level text or identifiers were printed.")

if __name__ == "__main__":
    main()
