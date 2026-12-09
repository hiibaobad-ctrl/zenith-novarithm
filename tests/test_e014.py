import unittest

import numpy as np
import pandas as pd

from evaluation.e014_joint import benefit_target, economic_detail, fit_policies, flip, reliability_flags


class JointPolicyTests(unittest.TestCase):
    def test_signed_benefit_matches_policy_cost_reduction(self):
        allow = np.array([0, 0, 2, 3, 4])
        reject = np.array([12, 8, 2, 0, 0])
        floor = np.array([False, True, True, True, False])
        labels = np.arange(5)
        benefit = benefit_target(labels, floor, allow, reject)
        np.testing.assert_array_equal(benefit, [12, -8, 0, 3, -4])
        decision = flip(floor, benefit, .75)
        np.testing.assert_array_equal(decision, [True, True, True, False, False])
        metrics = economic_detail(np.ones(5, bool), decision, floor, labels, allow, reject, np.eye(5))
        self.assertEqual((metrics["overrides"], metrics["beneficial"], metrics["harmful"]), (2, 2, 0))
        self.assertEqual(metrics["expected_cost_common_posterior"], metrics["loss"])

    def test_threshold_boundary_and_signal_isolation(self):
        floor = np.array([False, False, True])
        np.testing.assert_array_equal(flip(floor, np.array([.75, .751, 1.25]), [.75, .75, 1.25]),
                                      [False, True, True])
        p = np.array([[1, 0, 0, 0, 0], [.2] * 5, [1, 0, 0, 0, 0]])
        q = p.copy()
        q[2] = [0, 0, 0, 0, 1]
        flags = reliability_flags(p, q, np.array([0, 3, 3]), np.array([0, 0, 2, 3, 4]),
                                  np.array([12, 8, 2, 0, 0]))
        for idx, flag in enumerate(flags.values()):
            np.testing.assert_array_equal(flag, np.arange(3) == idx)

    def test_rejects_same_batch_and_labeled_target_before_fit(self):
        train = pd.DataFrame({"listing_batch": ["B03"]})
        for test in (pd.DataFrame({"listing_batch": ["B03"]}),
                     pd.DataFrame({"listing_batch": ["B04"], "tier": ["A"]})):
            with self.assertRaises(AssertionError):
                fit_policies(train, test, None, None, None, None)
