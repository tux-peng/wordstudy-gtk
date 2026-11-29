"""Offline tests for the Android MyBible registry parser."""
import io
import json
import unittest
from unittest.mock import patch
import zipfile
from wordstudy.module_downloader import parse_registry, DownloadError

class RegistryTests(unittest.TestCase):
    def sample(self):
        return {
            "hosts": [{"alias": "mirror", "path": "https://example.org/%s"}],
            "downloads": [
                {"abr": "KJV", "fil": "KJV.SQLite3", "lng": "en", "des": "King James Version",
                 "url": ["{mirror}KJV.SQLite3"], "upd": "2026-01-01", "siz": "4 MB"},
                {"abr": "ABC", "fil": "ABC.commentaries", "lng": "en",
                 "url": ["{mirror}ABC.commentaries"]},
                {"abr": "DICT", "fil": "DICT.dictionary", "lng": "en",
                 "url": ["https://example.org/DICT.dictionary"]},
                {"abr": "BAD", "fil": "../BAD.SQLite3", "url": ["{mirror}BAD.SQLite3"]},
                {"abr": "UNSUPPORTED", "fil": "UNSUPPORTED.book.SQLite3", "url": ["{mirror}x"]},
            ],
        }

    def test_json_catalog(self):
        result = parse_registry(json.dumps(self.sample()).encode())
        self.assertEqual({m.abbreviation for m in result}, {"KJV", "ABC", "DICT"})
        self.assertEqual({m.kind for m in result}, {"Bible", "Commentary", "Dictionary"})
        self.assertEqual(next(m for m in result if m.abbreviation == "KJV").urls,
                         ("https://example.org/KJV.SQLite3",))

    def test_sqlite3_suffix_does_not_make_non_bible_module_a_bible(self):
        source = self.sample()
        source["downloads"].extend([
            {"abr": "PLAN", "fil": "PLAN.plan.SQLite3",
             "url": ["{mirror}PLAN.plan.SQLite3"]},
            {"abr": "BOOK", "fil": "BOOK.book.SQLite3",
             "url": ["{mirror}BOOK.book.SQLite3"]},
            {"abr": "DEV", "fil": "DEV.devotions.SQLite3",
             "url": ["{mirror}DEV.devotions.SQLite3"]},
        ])
        names = {item.abbreviation for item in parse_registry(json.dumps(source).encode())}
        self.assertIn("KJV", names)
        self.assertTrue({"PLAN", "BOOK", "DEV", "UNSUPPORTED"}.isdisjoint(names))

    def test_zipped_catalog(self):
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as archive:
            archive.writestr("registry.json", json.dumps(self.sample()))
        self.assertEqual(len(parse_registry(out.getvalue())), 3)

    def test_registry_hidden_entries_are_excluded_by_default(self):
        source = self.sample()
        source["downloads"].extend([
            {"abr": "ALT", "fil": "ALT", "lng": "en", "url": ["{mirror}ALT"], "hid": True, "lic": "*"},
            {"abr": "NKJV", "fil": "NKJV", "lng": "en", "url": ["{mirror}NKJV"], "hid": True, "lic": "*"},
            {"abr": "AMP", "fil": "AMP", "lng": "en", "url": ["{mirror}AMP"], "hid": True, "lic": "*"},
            {"abr": "LICENSED", "fil": "LICENSED", "lng": "en",
             "url": ["{mirror}LICENSED"], "lic": "Attribution required"},
        ])
        with patch.dict("os.environ", {"WORDSTUDY_SHOW_HIDDEN_MODULES": "0"}):
            result = parse_registry(json.dumps(source).encode())
        names = {item.abbreviation for item in result}
        self.assertTrue({"ALT", "NKJV", "AMP"}.isdisjoint(names))
        self.assertIn("LICENSED", names)

    def test_hidden_override_for_testing(self):
        source = self.sample()
        source["downloads"].append(
            {"abr": "AMP", "fil": "AMP", "lng": "en", "url": ["{mirror}AMP"], "hid": True}
        )
        payload = json.dumps(source).encode()
        with patch.dict("os.environ", {"WORDSTUDY_SHOW_HIDDEN_MODULES": "1"}):
            result = parse_registry(payload)
            self.assertIn("AMP", {module.abbreviation for module in result})
        with patch.dict("os.environ", {"WORDSTUDY_SHOW_HIDDEN_MODULES": "0"}):
            result = parse_registry(payload, include_hidden=True)
            self.assertIn("AMP", {module.abbreviation for module in result})
            result = parse_registry(payload, include_hidden=False)
            self.assertNotIn("AMP", {module.abbreviation for module in result})

    def test_invalid_catalog(self):
        with self.assertRaises(DownloadError):
            parse_registry(b'{"downloads": {}}')

if __name__ == "__main__":
    unittest.main()
