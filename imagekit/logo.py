from __future__ import annotations

from PIL import Image

from imagekit.imaging import encoded_file, fit_inside, pad_square, resize_to_width, strip_metadata
from imagekit.types import EncodedFile

SQUARE_SIZES = [64, 128, 256, 512]
WIDTHS = [200, 400]


def logo_pack_from_image(
    image: Image.Image,
    stem: str,
    formats: list[str] | None = None,
    square_sizes: list[int] | None = None,
    widths: list[int] | None = None,
    quality: int = 80,
) -> list[EncodedFile]:
    """Transparent logo sizes for headers and UI, plus square marks."""
    formats = [fmt.upper() for fmt in (formats or ["PNG", "WEBP"])]
    square_sizes = square_sizes or SQUARE_SIZES
    widths = widths or WIDTHS
    image = strip_metadata(image)
    square = pad_square(image)
    files: list[EncodedFile] = []

    for size in square_sizes:
        if square.width < size:
            continue
        resized = square.resize((size, size), Image.Resampling.LANCZOS)
        for fmt in formats:
            files.append(encoded_file(f"{stem}-{size}.{fmt.lower()}", resized, fmt, quality))

    for width in widths:
        resized = resize_to_width(image, width)
        if resized is None:
            continue
        for fmt in formats:
            files.append(encoded_file(f"{stem}-w{width}.{fmt.lower()}", resized, fmt, quality))

    # Always include a reasonably sized original-ratio master
    master = fit_inside(image, (1024, 1024))
    for fmt in formats:
        files.append(encoded_file(f"{stem}-master.{fmt.lower()}", master, fmt, quality))

    return files
