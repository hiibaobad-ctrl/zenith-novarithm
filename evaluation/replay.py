"""Run the official validator and evaluator against a frozen prediction entry point."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def replay(package, predictor, mode):
    def run(script, *args, cwd=None):
        subprocess.run(
            [sys.executable, "-B", str(script), *map(str, args)],
            cwd=cwd,
            check=True,
        )

    with TemporaryDirectory(prefix="novarithm-") as scratch:
        work = Path(scratch)
        data = work / "data"
        run(package / "make_local_datadir.py", "--src", package,
            "--out", data, "--mode", mode)
        items = data / "test.csv"
        train = data / "train.csv"
        candidate = work / "candidate.csv"
        run(predictor, "--data-dir", data, "--out", candidate)
        run(package / "validate_submission.py", "--pred", candidate, "--items", items)

        if mode == "public":
            repeated = work / "repeated.csv"
            run(predictor, "--data-dir", data, "--out", repeated)
            if candidate.read_bytes() != repeated.read_bytes():
                raise RuntimeError("Public predictions differ between identical runs")
            print("Public predictions are byte-identical across both runs.", flush=True)
            return

        # baseline.py reads fixed names from its working directory.
        for source, name in ((train, "train.csv"), (items, "test_public.csv"),
                             (data / "cost_matrix.csv", "cost_matrix.csv")):
            shutil.copyfile(source, work / name)
        run(package / "baseline.py", cwd=work)
        baseline = work / "submission_baseline.csv"
        for name, prediction in (("Official category baseline", baseline),
                                 ("Frozen candidate", candidate)):
            print(f"\n=== {name} ===", flush=True)
            run(package / "evaluate.py", "--pred", prediction,
                "--truth", work / "data_truth.csv", "--items", items,
                "--train", train, cwd=data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--predictor", type=Path,
                        default=Path(__file__).resolve().parents[1] / "predict.py")
    parser.add_argument("--mode", choices=("val", "public"), default="val")
    args = parser.parse_args()
    replay(args.package.resolve(strict=True), args.predictor.resolve(strict=True), args.mode)


if __name__ == "__main__":
    main()
