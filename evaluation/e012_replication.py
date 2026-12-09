"""Independent E011 metric and bootstrap reproduction, with deletion sensitivity."""
import argparse
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from evaluation.e010_prediction import probabilities
from novarithm.features.structured import read_data
from predict import load_costs

MODELS = ("e001", "e002c-policy", "category-merchant-reg")
TIERS = ["S", "A", "B", "C", "D"]
GAINS = np.array([15, 7, 3, 1, 0])
WEIGHTS = 1 / np.log2(np.arange(2, 102))
CATEGORIES = ("Women Apparel", "Home & Living", "Beauty & Health")


def adjusted(gains, scores, lexical):
    discount = WEIGHTS[:len(gains)]
    best = np.sort(gains)[::-1][:100] @ discount
    chance = gains.mean() * discount.sum()
    if best <= 0 or chance / best >= 1 - 1e-9:
        return None
    order = np.lexsort((lexical, -scores))[:100]
    return (gains[order] @ discount - chance) / (best - chance)


def shop_blocks(shops, cold):
    members = defaultdict(list)
    for index, shop in enumerate(shops):
        members[shop].append(index)
    blocks = [[], []]
    for shop in sorted(members):
        rows = np.asarray(members[shop])
        if len(np.unique(cold[rows])) != 1:
            raise ValueError("A shop occurs in both cold-start strata.")
        blocks[int(cold[rows[0]])].append(rows)
    return blocks


def evaluate(rows, groups, lexical, labels, cold, floor, oracle, models):
    cohort = groups[rows]
    group_masks = [cohort == g for g in np.unique(cohort)]
    large = [mask for mask in group_masks if mask.sum() >= 20]
    other = [mask for mask in group_masks if mask.sum() < 20]
    if other:
        large.append(np.logical_or.reduce(other))
    gains = GAINS[labels[rows]]
    tie = lexical[rows]
    cold_rows = cold[rows]
    anchors = floor[rows].mean() - oracle[rows].mean()

    result = {}
    for name, (scores, losses, log, brier, errors, bins) in models.items():
        scores = scores[rows]
        parts = [adjusted(gains[mask], scores[mask], tie[mask]) for mask in large]
        usable = [part for part in parts if part is not None]
        macro = float(np.mean(usable)) if usable else 0.0
        cold_score = (adjusted(gains[cold_rows], scores[cold_rows], tie[cold_rows]) or 0.0
                      if cold_rows.any() else None)
        rank = .8 * macro + .2 * cold_score if cold_score is not None else macro
        loss = losses[rows].mean()
        decision = max(0.0, (floor[rows].mean() - loss) / anchors) if anchors > 1e-9 else 0.0
        ece = np.abs(np.bincount(bins[rows], weights=errors[rows], minlength=10)).sum() / len(rows)
        metrics = dict(ranking=rank, cold_ranking=cold_score, decision=decision,
                       objective=.6 * rank + .4 * decision, economic_loss=float(loss),
                       log_loss=float(log[rows].mean()), brier=float(brier[rows].mean()),
                       top_label_ece10=float(ece))
        for name_group in CATEGORIES:
            mask = cohort == name_group
            metrics[f"category:{name_group}"] = (adjusted(gains[mask], scores[mask], tie[mask])
                                                 if mask.sum() >= 20 else None)
        result[name] = metrics
    return result


def load_batch(package, source, batch, staging, artifact):
    with TemporaryDirectory(prefix="e012-") as directory:
        work = Path(directory)
        earlier = source[source.listing_batch < batch]
        target = source[source.listing_batch == batch]
        earlier.to_csv(work / "train.csv", index=False)
        target.drop(columns="tier").to_csv(work / "test.csv", index=False)
        for filename in ("shop_hist_monthly.csv", "category_trend.csv"):
            raw = pd.read_csv(package / filename)
            raw[raw.batch <= batch].to_csv(work / filename, index=False)
        (work / "cost_matrix.csv").write_bytes((package / "cost_matrix.csv").read_bytes())
        train, test = read_data(work)
        bank, intervention = probabilities(train, test)
        allow, reject = load_costs(work)
        bank["e002c-policy"] = bank["e001"]
        ids = test.item_id.astype(str)
        assert ids.is_unique and set(ids) == set(target.item_id.astype(str))
        out = pd.DataFrame({"item_id": ids, "shop_id": test.shop_id.astype(str),
                            "group": test.shop_main_cate.fillna("ALL").astype(str).str.strip().replace("", "ALL"),
                            "cold": (~test.shop_id.isin(train.shop_id)).to_numpy(),
                            "floor_allow": test.fulfillment_mode.eq("\u5168\u6258\u7ba1")})
        for model in MODELS:
            p = bank[model]
            for idx, tier in enumerate(TIERS):
                out[f"{model}:{tier}"] = p[:, idx]
            out[f"{model}:score"] = (p @ GAINS / 15).round(10)
            out[f"{model}:allow"] = intervention if model == "e002c-policy" else p @ allow <= p @ reject
        # Join outcomes only after predictions are fixed.
        truth = target.set_index("item_id").tier
        out["tier"] = ids.map(truth)
        costs = pd.DataFrame({"tier": TIERS, "allow": allow, "reject": reject}).set_index("tier")
        out["allow_cost"] = out.tier.map(costs.allow)
        out["reject_cost"] = out.tier.map(costs.reject)
        assert out.notna().all().all()
        out.to_csv(staging / artifact, index=False, float_format="%.17g")


def metrics_input(bank):
    ids = bank.item_id.to_numpy()
    assert len(np.unique(ids)) == len(ids)
    label = bank.tier.map({tier: i for i, tier in enumerate(TIERS)}).to_numpy()
    allows, rejects = bank.allow_cost.to_numpy(), bank.reject_cost.to_numpy()
    target = np.eye(5)[label]
    models = {}
    for model in MODELS:
        p = bank[[f"{model}:{tier}" for tier in TIERS]].to_numpy()
        peak = p.max(axis=1)
        models[model] = (
            bank[f"{model}:score"].to_numpy(),
            np.where(bank[f"{model}:allow"], allows, rejects),
            -np.log(np.clip(p[np.arange(len(p)), label], 1e-12, 1)),
            np.square(p - target).sum(axis=1),
            peak - (p.argmax(axis=1) == label),
            np.minimum((peak * 10).astype(int), 9),
        )
    return (bank.group.to_numpy(), ids, label, bank.cold.to_numpy(),
            np.where(bank.floor_allow, allows, rejects), np.minimum(allows, rejects), models)


def contrasts(metrics):
    return {f"{b} - {a}": {k: metrics[b][k] - v for k, v in metrics[a].items()
                            if v is not None and metrics[b][k] is not None}
            for a, b in combinations(MODELS, 2)}


def summarize(blocks, rng, repeat, metric_input, *, replacement):
    values = defaultdict(lambda: defaultdict(list))
    for _ in range(repeat):
        selected = []
        for group in blocks:
            if not group:
                continue
            # Generator.integers matches the published E011 draw stream.
            picks = (rng.integers(len(group), size=len(group)) if replacement else
                     rng.choice(len(group), size=max(1, int(.8 * len(group))), replace=False))
            selected.extend(group[i] for i in picks)
        for pair, metrics in contrasts(evaluate(np.concatenate(selected), *metric_input)).items():
            for metric, value in metrics.items():
                values[pair][metric].append(value)
    return {pair: {k: {"range": np.percentile(x, [2.5, 97.5]).tolist(), "n": len(x)}
                   for k, x in metrics.items()} for pair, metrics in values.items()}


def audit(output, reference, package=None):
    source = pd.read_csv(package / "train.csv", low_memory=False) if package else None
    if source is not None:
        output.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(11011)
    deletion_rng = np.random.default_rng(12012)
    for batch in ("B03", "B04", "B05"):
        filename = f"{batch}-paired.csv"
        if source is not None:
            load_batch(package, source, batch, output, filename)
        saved = json.loads((reference / f"{batch}.json").read_text(encoding="utf-8"))
        bank = pd.read_csv(output / filename, float_precision="round_trip")
        inputs = metrics_input(bank)
        blocks = shop_blocks(bank.shop_id.to_numpy(), inputs[3])
        point = evaluate(np.arange(len(bank)), *inputs)
        replay = summarize(blocks, rng, 999, inputs, replacement=True)
        sensitivity = summarize(blocks, deletion_rng, 999, inputs, replacement=False)
        point_error = max(abs(value - saved["point"][model][metric])
                          for model, metrics in point.items() for metric, value in metrics.items()
                          if value is not None)
        ci_errors = []
        for pair, metrics in saved["comparisons"].items():
            for metric, expected in metrics.items():
                observed = replay[pair][metric]
                assert observed["n"] == expected["draws"]
                ci_errors.extend(abs(x-y) for x, y in zip(observed["range"], expected["ci95"]))
        report = {"point": point, "bootstrap": replay, "80_percent_shop_deletion": sensitivity,
                  "max_point_difference": point_error, "max_interval_endpoint_difference": max(ci_errors),
                  "multi_category_shops": int((bank.groupby("shop_id").group.nunique() > 1).sum())}
        (output / f"{batch}-audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(batch, {key: value for key, value in report.items() if key.startswith("max_")}, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, help="Omit to rescore saved E012 paired banks.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reference", type=Path, default=Path("logs/e011-paired"))
    args = parser.parse_args()
    audit(args.out, args.reference, args.package)
