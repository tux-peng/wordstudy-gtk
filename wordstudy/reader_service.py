"""Toolkit-independent reading session shared by GTK and wxPython frontends.

No wx, gi, or platform UI imports are allowed in this module.
"""
from __future__ import annotations

from .modules import Library, Module, Verse
from .preferences import PreferencesStore
from .references import Reference, parse_reference
from .storage import UserData


class ReaderSession:
    """Current reading selection and navigation over the existing SQLite library."""

    def __init__(self, library: Library | None = None):
        self.library = library if library is not None else Library()
        self.userdata = UserData(self.library.data_dir)
        self.preference_store = PreferencesStore(self.library.data_dir)
        self.preferences = self.preference_store.load()
        self.bible: Module | None = None
        self.parallel_bible: Module | None = None
        self.reference = Reference(43, 3, 16)
        self.refresh_modules()

    def refresh_modules(self) -> None:
        """Refresh the inventory while retaining selections by installed file path."""
        old_primary = self.bible.path if self.bible else None
        old_parallel = self.parallel_bible.path if self.parallel_bible else None
        self.library.refresh()
        bibles = self.library.by_kind("bbl")
        self.bible = next((m for m in bibles if m.path == old_primary), None)
        if self.bible is None:
            self.bible = bibles[0] if bibles else None
        self.parallel_bible = next((m for m in bibles if m.path == old_parallel), None)
        if self.parallel_bible is None:
            self.parallel_bible = next((m for m in bibles if m != self.bible), None)
        if self.bible:
            self._ensure_valid_reference()

    def _ensure_valid_reference(self) -> None:
        if not self.bible:
            return
        books = self.library.books(self.bible)
        if not books:
            return
        book = self.reference.book if self.reference.book in books else books[0]
        chapters = self.library.chapters(self.bible, book)
        chapter = self.reference.chapter if self.reference.chapter in chapters else (chapters[0] if chapters else 1)
        self.reference = Reference(book, chapter, self.reference.verse if
                                   (book, chapter) == (self.reference.book, self.reference.chapter) else 1)

    def set_bible(self, module: Module | None) -> None:
        if module is not None and module not in self.library.by_kind("bbl"):
            raise ValueError("The selected Bible is not installed")
        self.bible = module
        if self.bible:
            self._ensure_valid_reference()
        if self.parallel_bible == self.bible:
            self.parallel_bible = next(
                (m for m in self.library.by_kind("bbl") if m != self.bible), None)

    def set_parallel(self, module: Module | None) -> None:
        if module is not None and module not in self.library.by_kind("bbl"):
            raise ValueError("The selected parallel Bible is not installed")
        self.parallel_bible = module

    def navigate(self, target: Reference | str) -> Reference:
        if self.bible is None:
            raise ValueError("Import a Bible module first")
        ref = parse_reference(target) if isinstance(target, str) else target
        if ref.book not in self.library.books(self.bible):
            raise ValueError("Selected book is not in this Bible")
        if ref.chapter not in self.library.chapters(self.bible, ref.book):
            raise ValueError("Selected chapter is not in this Bible")
        self.reference = ref
        return ref

    def move_chapter(self, delta: int) -> Reference:
        if not self.bible:
            raise ValueError("Import a Bible module first")
        books = self.library.books(self.bible)
        if not books:
            raise ValueError("Bible has no available books")
        book = self.reference.book if self.reference.book in books else books[0]
        chapters = self.library.chapters(self.bible, book)
        if self.reference.chapter in chapters:
            index = chapters.index(self.reference.chapter) + delta
            if 0 <= index < len(chapters):
                return self.navigate(Reference(book, chapters[index]))
        direction = 1 if delta > 0 else -1
        index = books.index(book) + direction
        if not 0 <= index < len(books):
            return self.reference
        next_book = books[index]
        next_chapters = self.library.chapters(self.bible, next_book)
        if not next_chapters:
            return self.reference
        return self.navigate(Reference(next_book, next_chapters[0 if delta > 0 else -1]))

    def verses(self, parallel: bool = False) -> list[Verse]:
        module = self.parallel_bible if parallel else self.bible
        if module is None:
            return []
        return self.library.verses(module, self.reference.book, self.reference.chapter)

    def get_note(self) -> str:
        return self.userdata.get_note(self.reference)

    def save_note(self, body: str, ref: Reference | None = None) -> None:
        self.userdata.save_note(ref or self.reference, body)

    def toggle_bookmark(self) -> bool:
        return self.userdata.toggle_bookmark(self.reference)
