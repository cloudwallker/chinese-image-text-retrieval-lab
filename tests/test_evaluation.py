import unittest

try:
    from lab.evaluation import metrics, validate_queries
except ImportError:
    metrics = validate_queries = None


class EvaluationTests(unittest.TestCase):
    def test_first_hit_profile_uses_first_of_multiple_positives(self):
        from lab.evaluation import first_hit_profile
        rows = [dict(id=str(i), category="test", relevant_ids=["a", "b"], ranked_ids=list(seq))
                for i, seq in enumerate(["ba", "1234a", "12345b", "123"])]
        report = first_hit_profile(rows)
        self.assertEqual(report["counts"], dict(rank_1=1, rank_2_to_5=1, beyond_5=1, not_found=1))
        self.assertEqual(report["top_5_misses"], [
            dict(id="2", category="test", first_rank=6),
            dict(id="3", category="test", first_rank=None)])

    def test_multiple_positives_have_distinct_hit_recall_and_ap(self):
        self.assertIsNotNone(metrics, '指标函数尚未实现')
        result = metrics(['b', 'x', 'a'], ['a', 'b'], 3)
        self.assertEqual(result['hit'], 1.)
        self.assertEqual(result['recall'], 1.)
        self.assertAlmostEqual(result['ap'], (1. + 2. / 3.) / 2.)
        self.assertEqual(metrics(['b', 'x', 'a'], ['a', 'b'], 1)['recall'], .5)

    def test_no_match_is_zero_and_duplicates_are_invalid(self):
        self.assertIsNotNone(metrics, '指标函数尚未实现')
        self.assertEqual(metrics(['x', 'y'], ['a'], 2), {'hit': 0., 'recall': 0., 'ap': 0., 'rr': 0.})
        with self.assertRaises(ValueError):
            metrics(['a', 'a'], ['a'], 2)
        with self.assertRaises(ValueError):
            metrics(['a'], [], 1)

    def test_reciprocal_rank_uses_only_the_first_positive_inside_the_cutoff(self):
        for k, expected in [(1, 0.), (2, .5), (4, .5)]:
            self.assertEqual(metrics(['x', 'b', 'a', 'y'], ['a', 'b'], k)['rr'], expected)

    def test_unknown_positive_is_not_silently_dropped(self):
        self.assertIsNotNone(validate_queries, '查询校验尚未实现')
        with self.assertRaises(ValueError):
            validate_queries([{'id': 'q', 'text': '鸟', 'relevant_ids': ['absent'], 'split': 'test', 'category': 'object'}], ['a'])
        validate_queries([{'id': 'q', 'text': '鸟', 'relevant_ids': ['a'], 'split': 'test', 'category': 'object'}], ['a'])


if __name__ == '__main__':
    unittest.main()
