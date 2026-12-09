"""Historical rolling-origin evaluation using the official evaluator and fixed variants."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, LGBMRegressor

from experiments.e002b_policy_intervention import business_policy, intervention_target
from experiments.e002c_frozen_transfer import FROZEN_THRESHOLD
from novarithm.features.bayesian import build_bayesian_features
from novarithm.features.structured import CATEGORICAL, build_features, read_data
from novarithm.models.experts import PARAMS, TIERS
from predict import GAIN, load_costs

REGULARIZED = dict(num_leaves=15, min_child_samples=100, reg_alpha=1.0, reg_lambda=10.0)
BAYES_COLUMNS = (
    ["bayes_category_n", "bayes_category_reliability", "bayes_merchant_n",
     "bayes_merchant_reliability", "bayes_merchant_entropy"]
    + [f"bayes_{group}_{tier}" for group in ("category", "merchant") for tier in TIERS]
)


def probabilities(train, test):
    assert train.listing_batch.max() < test.listing_batch.min()
    assert "tier" not in test and not set(train.item_id) & set(test.item_id)
    x, xv = build_features(train, test)
    labels = train.tier.map({tier: idx for idx, tier in enumerate(TIERS)}).to_numpy()
    bt = build_bayesian_features(train, train)
    bv = build_bayesian_features(train, test)
    xb = pd.concat([x, bt[BAYES_COLUMNS]], axis=1)
    xbv = pd.concat([xv, bv[BAYES_COLUMNS]], axis=1)
    predictions = {}
    for name, fit, target, params in [
        ("e001", x, xv, PARAMS),
        ("structured-reg", x, xv, PARAMS | REGULARIZED),
        ("category-merchant-reg", xb, xbv, PARAMS | REGULARIZED),
    ]:
        model = LGBMClassifier(**params).fit(fit, labels, categorical_feature=CATEGORICAL)
        assert list(model.classes_) == list(range(len(TIERS)))
        predictions[name] = model.predict_proba(target)
    groups = train.shop_main_cate.fillna("ALL").str.strip()
    prior = pd.crosstab(groups, train.tier).reindex(columns=TIERS, fill_value=0)
    prior = prior.div(prior.sum(axis=1), axis=0)
    fallback = train.tier.value_counts(normalize=True).reindex(TIERS, fill_value=0)
    predictions["official-baseline"] = prior.reindex(test.shop_main_cate.fillna("ALL").str.strip()).fillna(fallback).to_numpy()
    regression_params = {key: value for key, value in PARAMS.items() if key not in {"objective", "num_class"}}
    regressor = LGBMRegressor(**regression_params).fit(
        x, intervention_target(labels, business_policy(train)), categorical_feature=CATEGORICAL
    )
    intervention = np.logical_xor(business_policy(test), regressor.predict(xv) > FROZEN_THRESHOLD)
    return predictions, intervention


def calibration(p, labels):
    onehot = np.eye(len(TIERS))[labels]
    top = p.max(axis=1)
    correct = p.argmax(axis=1) == labels
    bins = np.minimum((top * 10).astype(int), 9)
    ece = sum(mask.mean() * abs(top[mask].mean() - correct[mask].mean())
              for idx in range(10) if (mask := bins == idx).any())
    return {"log_loss": float(-np.log(np.clip(p[np.arange(len(p)), labels], 1e-12, 1)).mean()),
            "brier": float(np.square(p - onehot).sum(axis=1).mean()), "top_label_ece10": float(ece)}


def run(package, out):
    out.mkdir(parents=True, exist_ok=False)
    source = pd.read_csv(package / "train.csv", low_memory=False)
    records = []
    for batch in ("B03", "B04", "B05"):
        with TemporaryDirectory(prefix="e010-") as scratch:
            work = Path(scratch)
            train_rows = source.loc[source.listing_batch < batch]
            target = source.loc[source.listing_batch == batch].drop(columns="tier")
            train_rows.to_csv(work / "train.csv", index=False)
            target.to_csv(work / "test.csv", index=False)
            for name in ("shop_hist_monthly.csv", "category_trend.csv"):
                table = pd.read_csv(package / name)
                table.loc[table.batch <= batch].to_csv(work / name, index=False)
            (work / "cost_matrix.csv").write_bytes((package / "cost_matrix.csv").read_bytes())
            train, test = read_data(work)
            banks, intervention = probabilities(train, test)
            allow, reject = load_costs(work)
            banks["e002c-policy"] = banks["e001"]
            for name, p in banks.items():
                scores = p @ GAIN / max(GAIN)
                if name == "official-baseline":
                    scores = scores.round(4)
                decision = intervention if name == "e002c-policy" else p @ allow <= p @ reject
                pd.DataFrame({"item_id": test.item_id, "score": scores,
                              "decision": np.where(decision, "\u653e\u884c", "\u9a73\u56de")}).to_csv(
                    work / f"{name}.csv", index=False, float_format="%.10f")
            truth = source.loc[source.listing_batch == batch, ["item_id", "tier", "shop_main_cate"]]
            truth = truth.rename(columns={"shop_main_cate": "group"})
            truth.to_csv(work / "truth.csv", index=False)
            lookup = truth.set_index("item_id").tier
            labels = test.item_id.map(lookup).map({tier: idx for idx, tier in enumerate(TIERS)}).to_numpy()
            for name, p in banks.items():
                result = subprocess.run(
                    [sys.executable, "-X", "utf8", "-B", str(package / "evaluate.py"),
                     "--pred", f"{name}.csv", "--truth", "truth.csv",
                     "--items", "test.csv", "--train", "train.csv"],
                    cwd=work, check=True, capture_output=True, encoding="utf-8",
                )
                (out / f"{batch}-{name}.txt").write_text(result.stdout, encoding="utf-8")
                metrics = {"batch": batch, "variant": name, "n": len(test), **calibration(p, labels)}
                records.append(metrics)
                print(json.dumps(metrics), flush=True)
    (out / "calibration.json").write_text(json.dumps(records, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    run(args.package.resolve(), args.out.resolve())
