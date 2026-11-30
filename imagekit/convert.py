from __future__ import annotations

import logging
from pathlib import Path

from PIL import Image

from imagekit.imaging import encode_bytes, resize_to_width, strip_metadata, to_rgb
from imagekit.types import EncodedFile

logger = logging.getLogger(__name__)

FORMAT_EXT = {
    "AVIF": ".avif",
    "WEBP": ".webp",
    "JPEG": ".jpg",
    "PNG": ".png",
}


def variant_name(stem: str, width: int | None, fmt: str) -> str:
    ext = FORMAT_EXT[fmt.upper()]
    if width is None:
        return f"{stem}{ext}"
    return f"{stem}-{width}w{ext}"


def encode_photo_variants(
    image: Image.Image,
    stem: str,
    formats: list[str],
    widths: list[int],
    quality: int = 80,
    include_full: bool = False,
) -> list[EncodedFile]:
    """Create responsive photo variants. Never upscales. Strips EXIF."""
    image = strip_metadata(image)
    outputs: list[EncodedFile] = []
    formats = [fmt.upper() for fmt in formats]

    variants: list[tuple[int | None, Image.Image]] = []
    for width in sorted(set(widths)):
        resized = resize_to_width(image, width)
        if resized is not None:
            variants.append((width, resized))

    if include_full or not variants:
        variants.append((None, image))

    for width, variant in variants:
        for fmt in formats:
            work = variant
            if fmt in {"JPEG", "AVIF"}:
                work = to_rgb(variant)
            data = encode_bytes(work, fmt, quality)
            outputs.append(
                EncodedFile(
                    name=variant_name(stem, width, fmt),
                    data=data,
                    width=work.width,
                    height=work.height,
                    format=fmt,
                )
            )
    return outputs


def write_encoded_files(files: list[EncodedFile], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for item in files:
        (output_dir / item.name).write_bytes(item.data)


def convert_to_avif(
    input_path: Path,
    output_path: Path,
    quality: int,
    widths: list[int],
    include_full: bool,
    force: bool,
) -> tuple[int, int, int]:
    """CLI-compatible AVIF conversion. Returns converted, skipped, failed."""
    from imagekit.io import load_image

    converted = skipped = failed = 0
    try:
        image = load_image(input_path)
        files = encode_photo_variants(
            image,
            stem=input_path.stem,
            formats=["AVIF"],
            widths=widths,
            quality=quality,
            include_full=include_full,
        )
        output_dir = output_path.parent
        output_dir.mkdir(parents=True, exist_ok=True)
        for item in files:
            dest = output_dir / item.name
            if dest.exists() and not force:
                skipped += 1
                continue
            dest.write_bytes(item.data)
            converted += 1
    except Exception as exc:
        logger.error(f"Failed to convert {input_path.name}: {exc}")
        failed += 1
    return converted, skipped, failed
