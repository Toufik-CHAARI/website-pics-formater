from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image

from imagekit.svg import rasterize_svg

RASTER_FORMATS = {".png", ".jpg", ".jpeg", ".webp"}
SUPPORTED_FORMATS = RASTER_FORMATS | {".svg"}


def load_image(source: Path | bytes, filename: str | None = None) -> Image.Image:
    """Load a raster or SVG image into a Pillow image (copied, pixels loaded)."""
    if isinstance(source, (bytes, bytearray)):
        name = filename or "upload.bin"
        suffix = Path(name).suffix.lower()
        data = bytes(source)
        if suffix == ".svg":
            return rasterize_svg(data)
        image = Image.open(BytesIO(data))
        image.load()
        return image.copy()

    path = Path(source)
    suffix = path.suffix.lower()
    if suffix == ".svg":
        return rasterize_svg(path.read_bytes())
    with Image.open(path) as image:
        image.load()
        return image.copy()


def collect_image_files(paths: list[Path], include_svg: bool = False) -> list[Path]:
    """Collect supported image files from files and directories."""
    allowed = SUPPORTED_FORMATS if include_svg else RASTER_FORMATS
    images: list[Path] = []
    seen: set[Path] = set()

    for path in paths:
        resolved = path.expanduser().resolve()
        if resolved.is_dir():
            for ext in allowed:
                for match in sorted(resolved.glob(f"*{ext}")) + sorted(resolved.glob(f"*{ext.upper()}")):
                    if match not in seen:
                        seen.add(match)
                        images.append(match)
        elif resolved.is_file():
            if resolved.suffix.lower() in allowed and resolved not in seen:
                seen.add(resolved)
                images.append(resolved)
    return images
