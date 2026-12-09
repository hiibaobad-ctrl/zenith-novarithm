"""Check E012 saved-bank point scores through the official submission CLI."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import pandas as pd

from evaluation.e012_replication import MODELS


def check(package, artifacts):
    source = pd.read_csv(package / "train.csv", low_memory=False)
    for batch in ("B03", "B04", "B05"):
        frame = pd.read_csv(artifacts / f"{batch}-paired.csv", float_precision="round_trip")
        point = json.loads((artifacts / f"{batch}-audit.json").read_text(encoding="utf-8"))["point"]
        with TemporaryDirectory(prefix="e012-official-") as root:
            work = Path(root)
            source.loc[source.listing_batch < batch, ["item_id", "shop_id"]].to_csv(
                work / "train.csv", index=False)
            source.loc[source.listing_batch == batch].drop(columns="tier").to_csv(
                work / "items.csv", index=False)
            frame[["item_id", "tier", "group"]].to_csv(work / "truth.csv", index=False)
            for model in MODELS:
                pd.DataFrame({"item_id": frame.item_id, "score": frame[f"{model}:score"],
                              "decision": frame[f"{model}:allow"].map({True: "\u653e\u884c", False: "\u9a73\u56de"})}).to_csv(
                    work / "pred.csv", index=False, float_format="%.10f")
                result = subprocess.run(
                    [sys.executable, "-X", "utf8", "-B", str(package / "evaluate.py"),
                     "--pred", "pred.csv", "--truth", "truth.csv", "--items", "items.csv",
                     "--train", "train.csv"], cwd=work, check=True, capture_output=True, encoding="utf-8"
                )
                patterns = {"objective": r"客观总分\s*:\s*([+-]?[\d.]+)",
                            "ranking": r"NDCG 部分\s*:[^\n]*=\s*([+-]?[\d.]+)",
                            "cold_ranking": r"冷启动子分[^\n]*?:\s*([+-]?[\d.]+)",
                            "decision": r"决策增量（计分）\s*=\s*([+-]?[\d.]+)"}
                for metric, pattern in patterns.items():
                    scored = float(re.search(pattern, result.stdout)[1])
                    if abs(scored - point[model][metric]) > .00005001:
                        raise ValueError(f"{batch} {model} {metric} differs from official CLI: {scored}")
                (artifacts / f"{batch}-{model}-official.txt").write_text(result.stdout, encoding="utf-8")
                print(batch, model, "official metrics match", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()
    check(args.package.resolve(), args.artifacts.resolve())
