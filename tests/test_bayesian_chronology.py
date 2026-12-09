import unittest

import pandas as pd
from pandas.testing import assert_frame_equal

from novarithm.features.bayesian import build_bayesian_features


class BayesianChronologyTests(unittest.TestCase):
    def test_only_earlier_labels_can_change_current_evidence(self):
        history = pd.DataFrame({
            "listing_batch": ["B01", "B02", "B03"],
            "tier": ["S", "A", "B"],
            "shop_main_cate": ["Home"] * 3,
            "fulfillment_mode": ["managed"] * 3,
            "cate_code": ["storage"] * 3,
            "shop_id": ["shop"] * 3,
        })
        target = history.iloc[[1]].drop(columns="tier")
        expected = build_bayesian_features(history, target)
        self.assertEqual(expected.loc[1, "bayes_merchant_n"], 1)

        changed = history.copy()
        changed.loc[1:, "tier"] = "D"
        assert_frame_equal(expected, build_bayesian_features(changed, target))

        changed.loc[0, "tier"] = "D"
        actual = build_bayesian_features(changed, target)
        self.assertLess(actual.loc[1, "bayes_merchant_S"],
                        expected.loc[1, "bayes_merchant_S"])
