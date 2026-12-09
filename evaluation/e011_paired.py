"""Paired shop-cluster uncertainty for the fixed E010 candidates."""
import argparse
from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from evaluation.e010_prediction import calibration, probabilities
from novarithm.features.structured import read_data
from novarithm.models.experts import TIERS
from predict import GAIN, load_costs

MODELS = ("e001", "e002c-policy", "category-merchant-reg")
CATEGORIES = ("Women Apparel", "Home & Living", "Beauty & Health")


def official_module(package):
    spec = spec_from_file_location("official_o1", package / "evaluate.py")
    evaluator = module_from_spec(spec)
    spec.loader.exec_module(evaluator)
    return evaluator


def draws(shops, cold, count, rng):
    # Preserve cold/seen shop counts. A shop contributes all of its target rows.
    blocks = [[], []]
    for shop in np.unique(shops):
        indices = np.flatnonzero(shops == shop)
        assert np.all(cold[indices] == cold[indices[0]])
        blocks[int(cold[indices[0]])].append(indices)
    for _ in range(count):
        yield np.concatenate([group[idx] for group in blocks if group
                              for idx in rng.integers(len(group), size=len(group))])


def measure(official, sample, items, groups, labels, cold, floor, predictions):
    # A duplicate occurrence needs a unique ID. Prefix with the original ID
    # to retain the organizer's lexical tie-breaking between distinct items.
    ids = [f"{items[i]}:{j}" for j, i in enumerate(sample)]
    truth = dict(zip(ids, np.asarray(TIERS)[labels[sample]]))
    category = dict(zip(ids, groups[sample]))
    cold_map = dict(zip(ids, cold[sample]))
    floor_map = dict(zip(ids, floor[sample]))
    result = {}
    for name, (probability, scores, decisions) in predictions.items():
        score = dict(zip(ids, scores[sample]))
        macro, _, per, skipped = official.eval_stratified(truth, score, category)
        cold_result = official.eval_cold(truth, score, cold_map)
        cold_rank = cold_result[3] if cold_result else None
        rank = ((1 - official.COLD_WEIGHT) * macro + official.COLD_WEIGHT * cold_rank
                if cold_result else macro)
        avg, decision, *_ = official.eval_decision(truth, dict(zip(ids, decisions[sample])),
                                                   score, floor_map)
        metrics = {"ranking": rank, "cold_ranking": cold_rank, "decision": decision,
                   "objective": .6 * rank + .4 * decision, "economic_loss": avg,
                   **calibration(probability[sample], labels[sample])}
        metrics.update({f"category:{group}": per[group][2] if group in per and group not in skipped
                        else None for group in CATEGORIES})
        result[name] = metrics
    return result


def run(package, output, repetitions, seed):
    output.mkdir(parents=True, exist_ok=False)
    official = official_module(package)
    source = pd.read_csv(package / "train.csv", low_memory=False)
    rng = np.random.default_rng(seed)
    for batch in ("B03", "B04", "B05"):
        with TemporaryDirectory(prefix="e011-") as root:
            work = Path(root)
            source.loc[source.listing_batch < batch].to_csv(work / "train.csv", index=False)
            source.loc[source.listing_batch == batch].drop(columns="tier").to_csv(
                work / "test.csv", index=False)
            for name in ("shop_hist_monthly.csv", "category_trend.csv"):
                table = pd.read_csv(package / name)
                table.loc[table.batch <= batch].to_csv(work / name, index=False)
            (work / "cost_matrix.csv").write_bytes((package / "cost_matrix.csv").read_bytes())
            train, target = read_data(work)
            bank, intervention = probabilities(train, target)
            allow, reject = load_costs(work)
            bank["e002c-policy"] = bank["e001"]
            predictions = {}
            for name in MODELS:
                p = bank[name]
                decisions = intervention if name == "e002c-policy" else p @ allow <= p @ reject
                predictions[name] = (p, (p @ GAIN / max(GAIN)).round(10),
                                     np.where(decisions, "\u653e\u884c", "\u9a73\u56de"))
            outcome = source.loc[source.listing_batch == batch].set_index("item_id")["tier"]
            items = target.item_id.astype(str).to_numpy()
            labels = target.item_id.map(outcome).map({tier: idx for idx, tier in enumerate(TIERS)}).to_numpy()
            groups = target.shop_main_cate.fillna("ALL").astype(str).str.strip().replace("", "ALL").to_numpy()
            shops = target.shop_id.astype(str).to_numpy()
            cold = (~target.shop_id.isin(train.shop_id)).to_numpy()
            floor_by_item = official.floor_decisions(target.fillna("").astype(str).to_dict("records"))
            floor = np.asarray([floor_by_item[item] for item in items])
            args = (items, groups, labels, cold, floor, predictions)
            point = measure(official, np.arange(len(items)), *args)
            samples = {f"{b} - {a}": {metric: [] for metric in point[a]}
                       for a, b in combinations(MODELS, 2)}
            for indices in draws(shops, cold, repetitions, rng):
                replicate = measure(official, indices, *args)
                for a, b in combinations(MODELS, 2):
                    for metric, values in samples[f"{b} - {a}"].items():
                        x, y = replicate[b][metric], replicate[a][metric]
                        if x is not None and y is not None:
                            values.append(x - y)
            comparisons = {}
            for pair, metrics in samples.items():
                b, a = pair.split(" - ")
                comparisons[pair] = {
                    metric: {"delta": point[b][metric] - point[a][metric],
                             "ci95": np.quantile(values, [.025, .975]).tolist(), "draws": len(values)}
                    for metric, values in metrics.items()
                    if values and point[a][metric] is not None and point[b][metric] is not None
                }
            report = {"batch": batch, "rows": len(items), "shops": len(set(shops)),
                      "cold_shops": len(set(shops[cold])), "cold_rows": int(cold.sum()),
                      "seed": seed, "repetitions": repetitions, "point": point, "comparisons": comparisons}
            (output / f"{batch}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            print(batch, report["shops"], {name: round(row["objective"], 4)
                                           for name, row in point.items()}, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--repetitions", type=int, default=999)
    parser.add_argument("--seed", type=int, default=11011)
    args = parser.parse_args()
    run(args.package.resolve(), args.out, args.repetitions, args.seed)
