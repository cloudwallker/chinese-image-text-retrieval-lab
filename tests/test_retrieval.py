import unittest
import numpy as np

try:
    from lab.retrieval import normalize, rank_scores, parse_negative, combine_scores
except ImportError:
    normalize = rank_scores = parse_negative = combine_scores = None


class RetrievalTests(unittest.TestCase):
    def test_large_gallery_ties_and_score_floor(self):
        scores = np.arange(2000) % 7
        ids = list(range(len(scores)))
        self.assertEqual([x['id'] for x in rank_scores(ids, scores, 10, min_score=6)],
                         list(range(6, 76, 7)))
        self.assertEqual(rank_scores(ids, scores, 10, min_score=7), [])
        self.assertEqual(len(rank_scores([1, 2], [.1, .2], 5, min_score=.2)), 1)
        for bad in (True, float('nan'), '1'):
            with self.assertRaises(ValueError):
                rank_scores(ids, scores, 1, min_score=bad)

    def test_normalization_preserves_direction_and_rejects_zero(self):
        self.assertIsNotNone(normalize, '归一化函数尚未实现')
        np.testing.assert_allclose(normalize([[3., 4.], [6., 8.]]), [[.6, .8], [.6, .8]])
        with self.assertRaises(ValueError):
            normalize([[0., 0.]])
        with self.assertRaises(ValueError):
            normalize([[float('nan'), 1.]])

    def test_normalization_of_large_finite_vectors_keeps_unit_direction(self):
        largest = np.finfo(np.float32).max
        diagonal = 2 ** -.5
        cases = [([1e30, 1e30], [diagonal, diagonal]),
                 ([[1e30, -1e30], [largest, largest]],
                  [[diagonal, -diagonal], [diagonal, diagonal]])]
        for values, expected in cases:
            with self.subTest(values=values):
                normalized = normalize(values)
                self.assertEqual(normalized.dtype, np.float32)
                self.assertTrue(np.isfinite(normalized).all())
                np.testing.assert_allclose(
                    np.linalg.norm(normalized, axis=-1), 1., rtol=1e-6)
                np.testing.assert_allclose(normalized, expected, rtol=1e-6)

    def test_normalization_still_rejects_vectors_below_minimum_norm(self):
        for values in ([1e-13, 0.], [[1., 0.], [1e-13, 0.]]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                normalize(values)
        np.testing.assert_allclose(normalize([1e-12, 0.]), [1., 0.])

    def test_rank_is_stable_and_never_invents_candidates(self):
        self.assertIsNotNone(rank_scores, '排序函数尚未实现')
        ranked = rank_scores(['a', 'b', 'c'], [.2, .8, .8], 2)
        self.assertEqual([item['id'] for item in ranked], ['b', 'c'])
        with self.assertRaises(ValueError):
            rank_scores(['a'], [.1], 0)

    def test_negative_condition_is_visible_and_explicit(self):
        self.assertIsNotNone(parse_negative, '否定解析尚未实现')
        self.assertEqual(parse_negative('杯子，不要红色'), {'positive': '杯子', 'negative': '红色'})
        self.assertEqual(parse_negative('花瓶，但不含蓝色'), {'positive': '花瓶', 'negative': '蓝色'})
        self.assertEqual(parse_negative('红色的花'), {'positive': '红色的花', 'negative': ''})
        with self.assertRaises(ValueError):
            parse_negative('不要红色')
        with self.assertRaises(ValueError):
            parse_negative('   ')

    def test_negative_penalty_changes_order_without_claiming_probability(self):
        self.assertIsNotNone(combine_scores, '分数组合尚未实现')
        np.testing.assert_allclose(combine_scores([.7, .6], [.9, .1], .5), [.25, .55])
        with self.assertRaises(ValueError):
            combine_scores([.7], [.9], -1)


if __name__ == '__main__':
    unittest.main()
