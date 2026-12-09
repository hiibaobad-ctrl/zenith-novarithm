import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from lightgbm import Booster, LGBMClassifier

from novarithm.features.structured import build_features, read_data
from predict import business_floor


class ReleaseTests(unittest.TestCase):
    def test_missing_optional_tables_and_fields(self):
        with TemporaryDirectory() as root:
            path = Path(root)
            pd.DataFrame({"item_id": ["A"], "listing_batch": ["B01"], "tier": ["S"]}).to_csv(
                path / "train.csv", index=False)
            pd.DataFrame({"item_id": ["B"], "listing_batch": ["B02"], "n_attr_rows": [-1]}).to_csv(
                path / "test.csv", index=False)
            train, test = read_data(path)
            x, xv = build_features(train, test)
            self.assertEqual(x.shape, xv.shape)
            self.assertFalse(business_floor(test)[0])
            self.assertTrue(business_floor(test.drop(columns="n_attr_rows"))[0])

    def test_lightgbm_model_round_trip(self):
        x = np.arange(80).reshape(-1, 1)
        model = LGBMClassifier(n_estimators=2, n_jobs=1, verbosity=-1).fit(x, np.arange(80) % 5)
        restored = Booster(model_str=model.booster_.model_to_string())
        np.testing.assert_allclose(restored.predict(x), model.predict_proba(x))
