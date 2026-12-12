"""Safe, native wxHTML article reader with inline module-local images.

Uses wx.MemoryFSHandler for image data; no downloads, temp image files,
JavaScript, or arbitrary URLs are involved in rendering module content.
"""
from __future__ import annotations

import html
import io
from uuid import uuid4
from typing import Callable, Iterable

import wx
import wx.html

from .markup import Span


class BookArticleView(wx.html.HtmlWindow):
    _memory_handler_installed = False

    def __init__(self, parent: wx.Window):
        if not BookArticleView._memory_handler_installed:
            wx.FileSystem.AddHandler(wx.MemoryFSHandler())
            wx.InitAllImageHandlers()
            BookArticleView._memory_handler_installed = True
        super().__init__(parent, style=wx.html.HW_SCROLLBAR_AUTO | wx.BORDER_NONE)
        self.SetBorders(8)
        self._files: list[str] = []
        self._article_html = ""
        self._background_color = "#ffffff"
        self._text_color = "#181818"
        self._link_color = "#326cb0"
        self._red_color = "#b41e2a"
        self.Bind(wx.EVT_WINDOW_DESTROY, self._on_destroy)

    def _on_destroy(self, event: wx.WindowDestroyEvent) -> None:
        if event.GetEventObject() is self:
            self._clear_files()
        event.Skip()

    def _clear_files(self) -> None:
        for name in self._files:
            wx.MemoryFSHandler.RemoveFile(name)
        self._files.clear()

    def set_display_font(self, font: wx.Font) -> None:
        """Set the article's base typeface and point size."""
        face = font.GetFaceName() or wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT).GetFaceName()
        self.SetStandardFonts(max(6, font.GetPointSize()), face, face)

    def set_display_colors(self, background: str, text: str,
                           link: str, red: str) -> None:
        """Set reader colors used by the native HTML article renderer."""
        self._background_color = background
        self._text_color = text
        self._link_color = link
        self._red_color = red
        self.SetBackgroundColour(wx.Colour(background))
        self.SetForegroundColour(wx.Colour(text))
        self.Refresh()

    def OnOpeningURL(self, kind: int, url: str):
        # The article is built from escaped styled spans; only its own
        # in-memory PNGs are allowed to be loaded.
        if kind == wx.html.HTML_URL_IMAGE and url.startswith("memory:"):
            if url[7:] in self._files:
                return wx.html.HTML_OPEN, ""
        return wx.html.HTML_BLOCK, ""

    def show_article(self, title: str, spans: Iterable[Span],
                     image_resource: Callable[[str], bytes | None] | None = None) -> None:
        """Render safe markup with any module-local images inline, scaled to fit."""
        new_files: list[str] = []
        pieces = [
            '<html><body '
            f'bgcolor="{html.escape(self._background_color, quote=True)}" '
            f'text="{html.escape(self._text_color, quote=True)}">',
            f'<h3>{html.escape(title)}</h3>',
        ]
        image_width = max(240, self.GetClientSize().width - 32)
        for span in spans:
            if span.image:
                blob = image_resource(span.image) if image_resource else None
                if not blob:
                    pieces.append(f'<p><i>[Image unavailable: {html.escape(span.image)}]</i></p>')
                    continue
                try:
                    img = wx.Image(io.BytesIO(blob), wx.BITMAP_TYPE_ANY)
                    if not img.IsOk():
                        raise ValueError("Unsupported image")
                    # Fit the image to the current article width; preserve ratio
                    # and never upscale small diagrams.
                    factor = min(1.0, image_width / max(1, img.GetWidth()))
                    if factor < 1.0:
                        img = img.Scale(
                            max(1, int(img.GetWidth() * factor)),
                            max(1, int(img.GetHeight() * factor)),
                            wx.IMAGE_QUALITY_HIGH,
                        )
                    filename = f"wordstudy-{uuid4().hex}.png"
                    wx.MemoryFSHandler.AddFile(filename, img, wx.BITMAP_TYPE_PNG)
                    new_files.append(filename)
                    pieces.append(
                        f'<p><img src="memory:{filename}" '
                        f'alt="{html.escape(span.image, quote=True)}"></p>'
                    )
                except (OSError, ValueError, RuntimeError):
                    pieces.append(f'<p><i>[Cannot display: {html.escape(span.image)}]</i></p>')
                continue

            content = html.escape(span.text).replace("\n", "<br>")
            if not content:
                continue
            styles = span.styles
            if "bold" in styles or "heading" in styles:
                content = f"<b>{content}</b>"
            if "italic" in styles:
                content = f"<i>{content}</i>"
            if "red" in styles:
                content = f'<font color="{self._red_color}">{content}</font>'
            # Don't follow external URLs embedded in third-party modules.
            if span.link:
                content = f'<u><font color="{self._link_color}">{content}</font></u>'
            pieces.append(content)

        pieces.append("</body></html>")
        self._article_html = "".join(pieces)
        self._files, previous = new_files, self._files
        try:
            self.SetPage(self._article_html)
        finally:
            for name in previous:
                wx.MemoryFSHandler.RemoveFile(name)

    def show_message(self, message: str) -> None:
        self.show_article("", [Span(message)])
