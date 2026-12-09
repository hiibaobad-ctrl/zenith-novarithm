"""E014 matched ranking and fulfillment-floor intervention experiment."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from threadpoolctl import threadpool_limits

from evaluation.e010_prediction import BAYES_COLUMNS, REGULARIZED, probabilities
from evaluation.e011_paired import official_module
from evaluation.e012_replication import evaluate, shop_blocks
from experiments.e002c_frozen_transfer import FROZEN_THRESHOLD
from novarithm.features.bayesian import build_bayesian_features
from novarithm.features.structured import CATEGORICAL, build_features, read_data
from novarithm.models.experts import PARAMS, TIERS
from predict import GAIN, load_costs


def benefit_target(labels, floor, allow, reject):
    margin = reject[labels] - allow[labels]
    return np.where(floor, -margin, margin)


def flip(floor, benefit, threshold):
    return np.logical_xor(floor, benefit > threshold)


def reliability_flags(p, q, support, allow, reject):
    entropy = -(p * np.log(np.clip(p, 1e-12, 1))).sum(axis=1) / np.log(len(TIERS))
    spread = np.abs((p - q) @ (reject - allow))
    return {"support": support < 3, "entropy": entropy > .8, "disagreement": spread > 1}


def economic_detail(mask, decisions, floor, label, allow, reject, common):
    cost = np.where(decisions, allow[label], reject[label])
    baseline = np.where(floor, allow[label], reject[label])
    change = decisions != floor
    return {"rows": int(mask.sum()), "loss": float(cost[mask].mean()),
            "expected_cost_common_posterior": float(np.where(decisions, common @ allow, common @ reject)[mask].mean()),
            "missed_SA": int((mask & (label <= 1) & ~decisions).sum()),
            "harmful_approvals": int((mask & decisions & (allow[label] > reject[label])).sum()),
            "overrides": int((mask & change).sum()),
            "beneficial": int((mask & change & (cost < baseline)).sum()),
            "harmful": int((mask & change & (cost > baseline)).sum()),
            "neutral": int((mask & change & (cost == baseline)).sum())}


def fit_policies(train, test, floor, train_floor, allow, reject):
    assert train.listing_batch.max() < test.listing_batch.min() and "tier" not in test
    start = perf_counter()
    bank, primary = probabilities(train, test)
    frozen_time = perf_counter() - start
    x, xv = build_features(train, test)
    bt, bv = build_bayesian_features(train, train), build_bayesian_features(train, test)
    labels = train.tier.map({tier: i for i, tier in enumerate(TIERS)}).to_numpy()
    target = benefit_target(labels, train_floor, allow, reject)
    params = {k: v for k, v in (PARAMS | REGULARIZED).items() if k not in {"objective", "num_class"}}
    models, runtime = {}, {"frozen_bank_seconds": frozen_time}
    for name, a, b in [
        ("structured", x, xv),
        ("category-merchant", pd.concat([x, bt[BAYES_COLUMNS]], axis=1),
         pd.concat([xv, bv[BAYES_COLUMNS]], axis=1)),
    ]:
        start = perf_counter()
        model = LGBMRegressor(**params).fit(a, target, categorical_feature=CATEGORICAL)
        models[name] = model.predict(b)
        runtime[f"{name}_intervention_seconds"] = perf_counter() - start
    s, c = bank["e001"], bank["category-merchant-reg"]
    support = bv.bayes_merchant_n.to_numpy()
    benefit = models["category-merchant"]
    flags = reliability_flags(c, s, support, allow, reject)
    gate = FROZEN_THRESHOLD + .5 * np.logical_or.reduce(tuple(flags.values()))
    policies = {
        "e001": (s, s @ allow <= s @ reject),
        "e002c": (s, primary),
        "category-merchant": (c, c @ allow <= c @ reject),
        "ranking-hybrid": (c, primary),
        "matched-structured": (c, flip(floor, models["structured"], FROZEN_THRESHOLD)),
        "matched-hybrid": (c, flip(floor, benefit, FROZEN_THRESHOLD)),
        "fixed-conservative": (c, flip(floor, benefit, 1.25)),
        "adaptive-conservative": (c, flip(floor, benefit, gate)),
        "fulfillment-floor": (c, floor),
    }
    for signal, flag in flags.items():
        policies[f"guard-{signal}"] = (c, flip(floor, benefit, FROZEN_THRESHOLD + .5 * flag))
    runtime["model_fit_predict_seconds"] = frozen_time + sum(
        value for key, value in runtime.items() if key.endswith("_intervention_seconds"))
    return policies, support, flags, runtime


def run(package, out, repetitions):
    out.mkdir(parents=True, exist_ok=False)
    official = official_module(package)
    source = pd.read_csv(package / "train.csv", low_memory=False)
    rng = np.random.default_rng(14014)
    tiers = {tier: index for index, tier in enumerate(TIERS)}
    for batch in ("B03", "B04", "B05"):
        start = perf_counter()
        with TemporaryDirectory(prefix="e014-") as tmp:
            path = Path(tmp)
            earlier = source[source.listing_batch < batch]
            target = source[source.listing_batch == batch]
            earlier.to_csv(path / "train.csv", index=False)
            target.drop(columns="tier").to_csv(path / "test.csv", index=False)
            for name in ("shop_hist_monthly.csv", "category_trend.csv"):
                table = pd.read_csv(package / name)
                table[table.batch <= batch].to_csv(path / name, index=False)
            train, test = read_data(path)
            allow, reject = load_costs(package)
            def floor_for(frame):
                mapping = official.floor_decisions(frame.fillna("").astype(str).to_dict("records"))
                return frame.item_id.map(mapping).eq("\u653e\u884c").to_numpy()
            floor = floor_for(test)
            policies, support, flags, runtime = fit_policies(train, test, floor, floor_for(train), allow, reject)

        labels = test.item_id.map(target.set_index("item_id").tier).map(tiers).to_numpy()
        cold = (~test.shop_id.isin(train.shop_id)).to_numpy()
        assert np.array_equal(cold, support == 0)
        groups = test.shop_main_cate.fillna("ALL").str.strip().replace("", "ALL").to_numpy()
        ids = test.item_id.astype(str).to_numpy()
        a, r = allow[labels], reject[labels]
        onehot = np.eye(len(TIERS))[labels]
        prepared = {}
        economics = {}
        for name, (p, decision) in policies.items():
            peak = p.max(axis=1)
            prepared[name] = ((p @ GAIN / 15).round(10), np.where(decision, a, r),
                              -np.log(np.clip(p[np.arange(len(p)), labels], 1e-12, 1)),
                              np.square(p - onehot).sum(axis=1),
                              peak - (p.argmax(axis=1) == labels), np.minimum((peak * 10).astype(int), 9))
            masks = {"all": np.ones(len(labels), bool), "cold": cold, "sparse": (support >= 1) & (support <= 2),
                     "established": support >= 3}
            economics[name] = {k: economic_detail(mask, decision, floor, labels, allow, reject,
                                                 policies["category-merchant"][0])
                               for k, mask in masks.items() if mask.any()}
        floor_cost, oracle_cost = np.where(floor, a, r), np.minimum(a, r)
        rank_models = {name: prepared[name] for name in ("e001", "category-merchant")}
        rank_source = {name: "e001" if p is policies["e001"][0] else "category-merchant"
                       for name, (p, _) in policies.items()}
        loss_arrays = np.stack([parts[1] for parts in prepared.values()])

        def score(rows):
            ranking = evaluate(rows, groups, ids, labels, cold, floor_cost, oracle_cost, rank_models)
            average = loss_arrays[:, rows].mean(axis=1)
            reference = floor_cost[rows].mean()
            span = reference - oracle_cost[rows].mean()
            measured = {}
            for (name, model), loss in zip(rank_source.items(), average):
                row = ranking[model].copy()
                row["stratified_ranking"] = ((row["ranking"] - .2 * row["cold_ranking"]) / .8
                                             if row["cold_ranking"] is not None else row["ranking"])
                row["economic_loss"] = float(loss)
                row["decision"] = max(0., (reference - loss) / span) if span > 1e-9 else 0.
                row["objective"] = .6 * row["ranking"] + .4 * row["decision"]
                measured[name] = row
            return measured
        point = score(np.arange(len(ids)))
        truth = dict(zip(ids, np.asarray(TIERS)[labels]))
        floor_map = dict(zip(ids, np.where(floor, "\u653e\u884c", "\u9a73\u56de")))
        for name, (_, decisions) in policies.items():
            scores = dict(zip(ids, prepared[name][0]))
            official_loss, official_decision, *_ = official.eval_decision(
                truth, dict(zip(ids, np.where(decisions, "\u653e\u884c", "\u9a73\u56de"))), scores, floor_map)
            macro, *_ = official.eval_stratified(truth, scores, dict(zip(ids, groups)))
            _, _, _, cold_rank = official.eval_cold(truth, scores, dict(zip(ids, cold)))
            assert np.allclose([official_loss, official_decision, macro, cold_rank],
                               [point[name][k] for k in ("economic_loss", "decision", "stratified_ranking", "cold_ranking")])
        pairs = [(name, "e002c") for name in policies if name != "e002c"] + [
            ("ranking-hybrid", "category-merchant"),
            ("matched-hybrid", "matched-structured"),
            ("matched-hybrid", "ranking-hybrid"),
            ("adaptive-conservative", "fixed-conservative"),
            ("adaptive-conservative", "matched-hybrid"),
            ("fixed-conservative", "matched-hybrid"),
        ]
        fields = [k for k in point["e001"] if not k.startswith("category:")]
        samples = {pair: {k: [] for k in fields} for pair in pairs}
        blocks = shop_blocks(test.shop_id.astype(str).to_numpy(), cold)
        for _ in range(repetitions):
            rows = np.concatenate([group[i] for group in blocks if group
                                   for i in rng.integers(len(group), size=len(group))])
            replicate = score(rows)
            for (left, right), metrics in samples.items():
                for k in metrics:
                    metrics[k].append(replicate[left][k] - replicate[right][k])
        intervals = {f"{left} - {right}": {
            k: {"delta": point[left][k] - point[right][k], "ci95": np.quantile(v, [.025, .975]).tolist()}
            for k, v in metrics.items()} for (left, right), metrics in samples.items()}
        runtime["total_seconds"] = perf_counter() - start
        result = dict(batch=batch, point=point, economics=economics, intervals=intervals,
                      runtime=runtime, signal_counts={k: int(v.sum()) for k, v in flags.items()},
                      repetitions=repetitions, seed=14014)
        (out / f"{batch}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(batch, {name: round(m["objective"], 4) for name, m in point.items()}, runtime, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--package", required=True, type=Path)
    cli.add_argument("--out", required=True, type=Path)
    cli.add_argument("--repetitions", type=int, default=999)
    options = cli.parse_args()
    if options.repetitions < 1:
        cli.error("--repetitions must be positive")
    with threadpool_limits(limits=1):
        run(options.package, options.out, options.repetitions)
