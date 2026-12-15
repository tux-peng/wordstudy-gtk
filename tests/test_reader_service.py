"""Headless checks for the wxPython migration's toolkit-neutral state."""
import ast
import tempfile
import unittest
from pathlib import Path

from fixtures import create_samples
from wordstudy.modules import Library
from wordstudy.reader_service import ReaderSession
from wordstudy.references import Reference


class ReaderSessionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.samples = create_samples(root / "fixtures")
        self.library = Library(root / "userdata")

    def test_empty_library_and_initial_import(self):
        session = ReaderSession(self.library)
        self.assertIsNone(session.bible)
        self.assertEqual(session.verses(), [])
        bible = self.library.import_file(self.samples[0])[0]
        session.refresh_modules()
        self.assertEqual(session.bible.path, bible.path)
        self.assertEqual(session.reference, Reference(43, 3, 16))
        self.assertEqual([v.ref.verse for v in session.verses()], [16, 17])

    def test_navigation_and_chapter_changes(self):
        self.library.import_file(self.samples[0])
        session = ReaderSession(self.library)
        session.navigate("John 3:17")
        self.assertEqual(session.reference.verse, 17)
        session.move_chapter(1)
        self.assertEqual(session.reference, Reference(45, 8, 1))
        session.move_chapter(-1)
        self.assertEqual(session.reference, Reference(43, 3, 1))
        with self.assertRaises(ValueError):
            session.navigate("John 7:1")

    def test_removal_falls_back_without_touching_notes(self):
        bible = self.library.import_file(self.samples[0])[0]
        session = ReaderSession(self.library)
        session.save_note("Persist across frontends")
        session.userdata.toggle_bookmark(session.reference)
        self.library.uninstall_module(bible)
        session.refresh_modules()
        self.assertIsNone(session.bible)
        self.assertEqual(session.get_note(), "Persist across frontends")
        self.assertTrue(session.userdata.has_bookmark(session.reference))

    def test_select_uninstalled_module_is_rejected(self):
        other = Library(self.library.data_dir.parent / "other")
        bible = other.import_file(self.samples[0])[0]
        session = ReaderSession(self.library)
        with self.assertRaises(ValueError):
            session.set_bible(bible)

    def test_wx_entrypoints_parse_without_optional_toolkit(self):
        # Ensures CI can validate syntax before wxPython is installed.
        root = Path(__file__).resolve().parent.parent / "wordstudy"
        for filename in ("wx_app.py", "wx_book_view.py", "wx_main.py", "reader_service.py"):
            with self.subTest(filename=filename):
                ast.parse((root / filename).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
