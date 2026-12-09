"""Build a frozen E011 candidate submission from organizer-shaped input data."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from evaluation.e010_prediction import BAYES_COLUMNS, REGULARIZED, probabilities
from experiments.e002c_frozen_transfer import FROZEN_THRESHOLD
from novarithm.models.experts import PARAMS
from novarithm.features.structured import read_data
from predict import GAIN, load_costs, write_details

CANDIDATES = ("e002c-policy", "category-merchant-reg", "e001")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--variant", choices=CANDIDATES, default=CANDIDATES[0])
    parser.add_argument("--dashboard-details", type=Path)
    args = parser.parse_args()
    if args.dashboard_details and args.dashboard_details.resolve() == args.out.resolve():
        parser.error("Dashboard details and submission must use different files.")
    train, target = read_data(args.data_dir)
    bank, intervention = probabilities(train, target)
    allow, reject = load_costs(args.data_dir)
    p = bank["e001" if args.variant == "e002c-policy" else args.variant]
    decision = intervention if args.variant == "e002c-policy" else p @ allow <= p @ reject
    pd.DataFrame({"item_id": target.item_id, "score": p @ GAIN / max(GAIN),
                  "decision": np.where(decision, "\u653e\u884c", "\u9a73\u56de")}).to_csv(
        args.out, index=False, float_format="%.10f")
    if args.dashboard_details:
        config = {"classification": PARAMS}
        if args.variant == "e002c-policy":
            config["intervention_threshold"] = FROZEN_THRESHOLD
            config["intervention_regression"] = {k: v for k, v in PARAMS.items()
                                                 if k not in {"objective", "num_class"}}
        elif args.variant == "category-merchant-reg":
            config = {"classification": PARAMS | REGULARIZED, "evidence_features": BAYES_COLUMNS}
        write_details(args.dashboard_details, args.out, train, target, p, args.variant, config)


if __name__ == "__main__":
    main()
