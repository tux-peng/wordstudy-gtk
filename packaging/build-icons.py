"""Generate native application icons from the existing SVG without a GUI."""
from pathlib import Path
import argparse

from PIL import Image
from wx.svg import SVGimage


def build_icons(output: Path) -> None:
    source = Path(__file__).resolve().with_name("org.wordstudy.WordStudyGTK.svg")
    svg = SVGimage.CreateFromFile(str(source))
    if svg.width <= 0 or svg.height <= 0:
        raise ValueError(f"Invalid SVG dimensions: {source}")
    output.mkdir(parents=True, exist_ok=True)

    # Render directly from vector artwork at Retina resolution.
    size = 1024
    scale = size / max(svg.width, svg.height)
    rgba = svg.Rasterize(
        tx=(size - svg.width * scale) / 2,
        ty=(size - svg.height * scale) / 2,
        scale=scale, width=size, height=size,
    )
    image = Image.frombytes("RGBA", (size, size), bytes(rgba))
    if image.getchannel("A").getbbox() is None:
        raise ValueError(f"SVG rendered an empty icon: {source}")
    image.save(output / "WordStudy.icns", format="ICNS")
    image.save(
        output / "WordStudy.ico", format="ICO",
        sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)],
    )
    # Confirm the generated native files are readable and contain large icons.
    for name, expected in (("WordStudy.icns", (1024, 1024)),
                           ("WordStudy.ico", (256, 256))):
        path = output / name
        with Image.open(path) as icon:
            if icon.size != expected:
                raise ValueError(f"Unexpected icon dimensions: {path}: {icon.size}")
            icon.load()
        print(f"Generated {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build_icons(parser.parse_args().output)
