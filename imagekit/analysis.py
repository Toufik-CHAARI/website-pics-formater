from __future__ import annotations

from dataclasses import dataclass, field
from math import gcd
from pathlib import Path

from PIL import Image

from imagekit.imaging import has_alpha
from imagekit.io import load_image

PHOTO_WIDTHS = [400, 665, 1200]
LOGO_SQUARE_SIZES = [64, 128, 256, 512]
LOGO_WIDTHS = [200, 400]
WEB_PHOTO_SIZE_WARN = 200_000

PRESETS = {
    "hero": {
        "label": "Hero / banner",
        "formats": ["AVIF", "WEBP"],
        "widths": [400, 665, 1200],
        "quality": 75,
        "include_full": False,
    },
    "content": {
        "label": "Content photo",
        "formats": ["AVIF", "WEBP"],
        "widths": [400, 665],
        "quality": 80,
        "include_full": False,
    },
    "card": {
        "label": "Card / thumbnail",
        "formats": ["AVIF", "WEBP"],
        "widths": [400],
        "quality": 75,
        "include_full": False,
    },
    "logo": {
        "label": "Logo pack",
        "formats": ["PNG", "WEBP"],
        "widths": LOGO_WIDTHS,
        "quality": 80,
        "include_full": False,
    },
    "favicon": {
        "label": "Favicon pack",
        "formats": ["ICO", "PNG"],
        "widths": [16, 32, 180, 192, 512],
        "quality": 100,
        "include_full": False,
    },
    "og": {
        "label": "Open Graph / social",
        "formats": ["JPEG", "WEBP"],
        "widths": [1200],
        "quality": 80,
        "include_full": False,
    },
}


@dataclass
class ImageReport:
    name: str
    width: int
    height: int
    format: str
    mode: str
    has_alpha: bool
    file_size: int
    megapixels: float
    aspect_ratio: str
    kind: str
    recommended_preset: str
    recommended_formats: list[str]
    recommended_widths: list[int]
    recommended_quality: int
    warnings: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def file_size_label(self) -> str:
        if self.file_size >= 1_048_576:
            return f"{self.file_size / 1_048_576:.2f} MB"
        if self.file_size >= 1024:
            return f"{self.file_size / 1024:.1f} KB"
        return f"{self.file_size} B"


def _aspect_ratio(width: int, height: int) -> str:
    if width <= 0 or height <= 0:
        return "—"
    divisor = gcd(width, height)
    return f"{width // divisor}:{height // divisor}"


def _usable_widths(source_width: int, candidates: list[int]) -> list[int]:
    return [w for w in candidates if w < source_width]


def analyze_image(image: Image.Image, filename: str, file_size: int) -> ImageReport:
    suffix = Path(filename).suffix.lower().lstrip(".")
    source_format = (image.format or suffix or "unknown").upper()
    alpha = has_alpha(image)
    ratio = image.width / image.height if image.height else 0
    squareish = 0.85 <= ratio <= 1.15
    is_svg = Path(filename).suffix.lower() == ".svg"

    warnings: list[str] = []
    notes: list[str] = []

    if is_svg or alpha:
        kind = "logo"
        preset = "logo"
        formats = ["PNG", "WEBP"]
        quality = 80
        widths = _usable_widths(image.width, LOGO_WIDTHS) or [min(image.width, 400)]
        notes.append("Transparency or SVG detected — keep PNG/WebP, do not flatten to AVIF.")
        if squareish:
            notes.append("Near-square logo — favicon pack is also a good fit.")
            preset = "favicon" if is_svg or (image.width <= 1024) else "logo"
            if preset == "favicon":
                formats = ["ICO", "PNG"]
    else:
        kind = "photo"
        preset = "hero" if image.width >= 1200 else ("content" if image.width >= 665 else "card")
        formats = ["AVIF", "WEBP"]
        quality = 75 if preset == "hero" else 80
        widths = _usable_widths(image.width, PHOTO_WIDTHS)
        if not widths:
            widths = []
            notes.append("Source is already small; a full-size encode is enough.")
        if source_format == "PNG":
            warnings.append("PNG photo without transparency — convert to AVIF/WebP/JPEG.")
        if file_size > WEB_PHOTO_SIZE_WARN:
            kind = "oversized"
            warnings.append("File is large for a website photo. Resize and compress before upload.")
            quality = 75
        if image.width > 1920:
            kind = "oversized"
            warnings.append("Width is above typical desktop need (1920px). Downscale for the web.")

    if is_svg:
        notes.append("Keep the original SVG as the source of truth; rasterize only the sizes you need.")

    return ImageReport(
        name=filename,
        width=image.width,
        height=image.height,
        format=source_format,
        mode=image.mode,
        has_alpha=alpha,
        file_size=file_size,
        megapixels=round((image.width * image.height) / 1_000_000, 2),
        aspect_ratio=_aspect_ratio(image.width, image.height),
        kind=kind,
        recommended_preset=preset,
        recommended_formats=formats,
        recommended_widths=widths,
        recommended_quality=quality,
        warnings=warnings,
        notes=notes,
    )


def analyze_path(path: Path) -> tuple[Image.Image, ImageReport]:
    path = path.expanduser().resolve()
    image = load_image(path)
    report = analyze_image(image, path.name, path.stat().st_size)
    return image, report
