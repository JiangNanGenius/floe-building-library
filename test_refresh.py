# SPDX-License-Identifier: MPL-2.0
import hashlib
import unittest
import refresh


class Addresses(unittest.TestCase):
    def setUp(self):
        self.pin = {'size': 1, 'hash': hashlib.sha256(b'a').hexdigest()}
        self.row = dict(id='s1', path='/scopia/table', icon=self.pin, model=self.pin)
        self.old = refresh.BASE + '/scopia/table.zip'
        self.new = '/assets/models/scopia/table.zip'

    def test_current_catalog(self):
        _, rows = refresh.catalog()
        self.assertGreaterEqual(len(rows), 300)
        self.assertEqual(len({r['model']['hash'] for r in rows}), len(rows))

    def test_complete_rotation_and_no_repeat(self):
        _, rows = refresh.catalog()
        seen = set()
        for slot in range(refresh.INTERVAL):
            _, checks = refresh.refresh('abc', rows, {}, slot, lambda *_: None)
            self.assertLessEqual(len(checks), 58)
            for entry in checks:
                self.assertNotIn(entry['file'], seen)
                seen.add(entry['file'])
        self.assertEqual(len(seen), len(rows) * 2)

    def test_identical_relocation_only(self):
        def load(url, limit):
            if url == refresh.SOURCE:
                return ('<img data-model="' + refresh.HOST + self.new + '">').encode()
            return None if url.endswith(self.old) else b'a'
        data, report = refresh.refresh('abc', [self.row], {}, None, load)
        self.assertEqual(data['routes'], {'s1.zip': self.new})
        self.assertEqual(report[0]['result'], 'relocated')
        recovered, _ = refresh.refresh('abc', [self.row], data, None, lambda *_: b'a')
        self.assertEqual(recovered['routes'], {})

    def test_failures_do_not_replace_last_good_or_change_pin(self):
        good = {'catalog': 'abc', 'routes': {'s1.zip': self.new}}
        for result, expected in [(b'b', 'changed'), (b'aa', 'changed'), (None, 'unavailable')]:
            data, report = refresh.refresh('abc', [self.row], good, None, lambda *_: result)
            self.assertEqual(data, good)
            self.assertEqual(report[0]['result'], expected)
        reset, _ = refresh.refresh('new', [self.row], good, None, lambda *_: None)
        self.assertEqual(reset['routes'], {})

    def test_route_for_a_different_model_is_never_reused(self):
        old = {'catalog': 'abc', 'routes': {'s1.zip': '/assets/scopia/chair.zip'}}
        result, _ = refresh.refresh('abc', [self.row], old, None, lambda *_: None)
        self.assertEqual(result['routes'], {})

    def test_external_targets_and_paths_rejected(self):
        bad = ['//x.org' + self.new, '/other/../a/scopia/table.zip', '/a/scopia/table.zip?x=1',
               self.new + '#a', self.new.replace('zip', 'png'), 'https://other.test' + self.new]
        for path in bad:
            self.assertFalse(refresh.allowed(path, 'zip'))


if __name__ == "__main__":
    unittest.main()
