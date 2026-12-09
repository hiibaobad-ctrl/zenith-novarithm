import unittest
import numpy as np

from evaluation.e012_replication import adjusted, shop_blocks
from evaluation.e012_copilot import audit


class ReplicationTests(unittest.TestCase):
    def test_shop_members_stay_together_across_categories(self):
        blocks = shop_blocks(np.array(["seen-1", "cold-1", "seen-1", "cold-2"]),
                             np.array([False, True, False, True]))
        self.assertEqual([[rows.tolist() for rows in group] for group in blocks],
                         [[[0, 2]], [[1], [3]]])
        with self.assertRaises(ValueError):
            shop_blocks(np.array(["same", "same"]), np.array([False, True]))

    def test_tied_duplicate_rank_matches_explicit_occurrence_ids(self):
        ids = np.array(["H-03", "H-01", "H-01", "H-02"])
        scores = np.ones(4)
        gains = np.array([1, 15, 15, 3])
        explicit = np.array([f"{item}:{i}" for i, item in enumerate(ids)])
        self.assertEqual(adjusted(gains, scores, ids), adjusted(gains, scores, explicit))
        self.assertAlmostEqual(adjusted(gains, scores, ids), 1.0)

    def test_copilot_quality_matrix(self):
        self.assertEqual(audit()["fixture_cases_passed"], 9)
