from __future__ import annotations

from PIL import Image, ImageColor

from imagekit.imaging import encoded_file, fit_inside, strip_metadata, to_rgba
from imagekit.types import EncodedFile

OG_SIZE = (1200, 630)


def _parse_color(value: str) -> tuple[int, int, int]:
    try:
        rgb = ImageColor.getrgb(value)
        return rgb[0], rgb[1], rgb[2]
    except ValueError:
        return (255, 255, 255)


def social_card_from_image(
    image: Image.Image,
    stem: str,
    background: str = "#ffffff",
    quality: int = 80,
    formats: list[str] | None = None,
) -> list[EncodedFile]:
    """Contain the image on a 1200x630 canvas."""
    formats = [fmt.upper() for fmt in (formats or ["JPEG", "WEBP"])]
    image = strip_metadata(to_rgba(image))
    canvas = Image.new("RGB", OG_SIZE, _parse_color(background))
    fitted = fit_inside(image, OG_SIZE)
    offset = ((OG_SIZE[0] - fitted.width) // 2, (OG_SIZE[1] - fitted.height) // 2)
    if fitted.mode == "RGBA":
        canvas.paste(fitted, offset, fitted)
    else:
        canvas.paste(fitted.convert("RGB"), offset)

    files: list[EncodedFile] = []
    for fmt in formats:
        ext = "jpg" if fmt == "JPEG" else fmt.lower()
        files.append(encoded_file(f"{stem}-og-1200x630.{ext}", canvas, fmt, quality))
    return files
