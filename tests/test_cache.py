import json
import tempfile
import unittest
from pathlib import Path

try:
    from lab.engine import gallery_fingerprint, load_gallery
except ImportError:
    gallery_fingerprint = load_gallery = None


class CacheTests(unittest.TestCase):
    def test_corrupt_archive_does_not_prevent_baseline_or_rebuilding(self):
        from lab.engine import RetrievalEngine
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'data').mkdir()
            (root / 'cache').mkdir()
            (root / 'one.jpg').write_bytes(b'image-content-for-fingerprint')
            item = {'id': 'one', 'file': 'one.jpg', 'title': '猫', 'caption': '猫', 'tags': ['猫']}
            (root / 'data/gallery.json').write_text(json.dumps({'items': [item]}), encoding='utf-8')
            (root / 'cache/image_index.npz').write_bytes(b'PK\x03\x04invalid zip archive')
            engine = RetrievalEngine(root)
            self.assertFalse(engine.index_ready)
            self.assertEqual(engine.search('猫', method='caption')['results'][0]['id'], 'one')

    def test_caption_exclusion_demotes_unwanted_terms_without_a_model(self):
        from lab.engine import RetrievalEngine
        from lab.server import validate_search
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'data').mkdir()
            items = []
            for color in ['红色', '蓝色']:
                name = color + '.jpg'
                (root / name).touch()
                items.append({'id': color, 'file': name, 'caption': color + ' 杯子'})
            (root / 'data/gallery.json').write_text(json.dumps({'items': items}), encoding='utf-8')
            engine = RetrievalEngine(root)
            query = validate_search({'query': '杯子，不要红色', 'method': 'caption_negative'})
            positive = engine.search('杯子')['results']
            self.assertEqual(positive[0]['id'], '红色')
            self.assertEqual(engine.search(**dict(query, negative_weight=0))['results'], positive)
            self.assertEqual(engine.search('杯子', 'caption_negative')['results'], positive)
            result = engine.search(**query)
            self.assertEqual([item['id'] for item in result['results']], ['蓝色', '红色'])
            self.assertEqual(result['parsed']['negative'], '红色')
            self.assertIsNone(engine.encoder)
            self.assertFalse(engine.index_ready)

    def test_image_changes_invalidate_same_name_cache(self):
        self.assertIsNotNone(gallery_fingerprint, '缓存指纹尚未实现')
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'one.bin').write_bytes(b'first')
            items = [{'id': 'one', 'file': 'one.bin'}]
            first = gallery_fingerprint(items, root, 'RN50-v1')
            (root / 'one.bin').write_bytes(b'other')
            self.assertNotEqual(first, gallery_fingerprint(items, root, 'RN50-v1'))
            self.assertNotEqual(first, gallery_fingerprint(items, root, 'RN50-v2'))

    def test_gallery_cannot_escape_project_or_repeat_ids(self):
        self.assertIsNotNone(load_gallery, '图库读取尚未实现')
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'data').mkdir()
            location = root / 'data/gallery.json'
            location.write_text(json.dumps({'items': [{'id': 'one', 'file': '../outside.jpg'}]}))
            with self.assertRaises(ValueError):
                load_gallery(root)

    def test_rebuild_never_labels_old_vectors_with_changed_gallery(self):
        from lab.engine import RetrievalEngine
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'data').mkdir()
            image = root / 'one.jpg'
            image.write_bytes(b'initial')
            location = root / 'data/gallery.json'
            item = {'id': 'one', 'file': image.name}
            location.write_text(json.dumps({'items': [item]}), encoding='utf-8')
            engine = RetrievalEngine(root)
            engine.encoder = Mock()
            engine.encoder.encode_image.return_value = [1., 0.]
            engine.prepare()
            cache = root / 'cache/image_index.npz'
            previous = cache.read_bytes()
            image.write_bytes(b'new version')

            def replace_image(path):
                path.write_bytes(b'changed during encoding')
                return [0., 1.]

            engine.encoder.encode_image.side_effect = replace_image
            with self.assertRaisesRegex(RuntimeError, '编码期间'):
                engine.prepare()
            self.assertFalse(engine.index_ready)
            self.assertIsNone(engine.vectors)
            self.assertEqual(cache.read_bytes(), previous)
            self.assertFalse(RetrievalEngine(root).index_ready)

            engine.encoder.encode_image.side_effect = None
            engine.prepare()
            self.assertTrue(engine.index_ready)
            location.write_text(json.dumps({'items': [{**item, 'id': 'two'}]}), encoding='utf-8')
            with self.assertRaisesRegex(RuntimeError, '清单'):
                engine.search('猫', method='clip')
            self.assertFalse(engine.index_ready)
            engine.encoder.encode_text.assert_not_called()


if __name__ == '__main__':
    unittest.main()
