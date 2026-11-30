from __future__ import annotations

import json
import logging
from pathlib import Path

from PIL import Image

from imagekit.imaging import encoded_file, pad_square
from imagekit.io import load_image
from imagekit.types import EncodedFile

ICO_SIZES = [(16, 16), (32, 32), (48, 48)]
PNG_SIZES = {
    "favicon-16x16.png": 16,
    "favicon-32x32.png": 32,
    "apple-touch-icon.png": 180,
    "android-chrome-192x192.png": 192,
    "android-chrome-512x512.png": 512,
}


def _resize_square(image: Image.Image, size: int) -> Image.Image:
    return image.resize((size, size), Image.Resampling.LANCZOS)


def _webmanifest(app_name: str) -> bytes:
    manifest = {
        "name": app_name,
        "short_name": app_name,
        "icons": [
            {
                "src": "/android-chrome-192x192.png",
                "sizes": "192x192",
                "type": "image/png",
            },
            {
                "src": "/android-chrome-512x512.png",
                "sizes": "512x512",
                "type": "image/png",
            },
        ],
        "theme_color": "#ffffff",
        "background_color": "#ffffff",
        "display": "standalone",
    }
    return (json.dumps(manifest, indent=2) + "\n").encode("utf-8")


def favicon_files_from_image(image: Image.Image, app_name: str = "App") -> list[EncodedFile]:
    square = pad_square(image)
    files: list[EncodedFile] = []

    ico = encoded_file("favicon.ico", square, "ICO")
    files.append(ico)

    for filename, size in PNG_SIZES.items():
        resized = _resize_square(square, size)
        files.append(encoded_file(filename, resized, "PNG"))

    files.append(
        EncodedFile(
            name="site.webmanifest",
            data=_webmanifest(app_name),
            width=0,
            height=0,
            format="JSON",
        )
    )
    return files


def convert_to_favicon(input_path: Path, output_dir: Path, app_name: str) -> bool:
    try:
        image = load_image(input_path)
        files = favicon_files_from_image(image, app_name)
        output_dir.mkdir(parents=True, exist_ok=True)
        for item in files:
            (output_dir / item.name).write_bytes(item.data)
        return True
    except Exception as exc:
        logging.getLogger(__name__).error(f"Failed to convert {input_path.name}: {exc}")
        return False


def find_input_image(script_dir: Path, input_path: Path | None) -> Path | None:
    from imagekit.io import SUPPORTED_FORMATS

    if input_path:
        resolved = input_path.expanduser().resolve()
        if not resolved.exists():
            return None
        if resolved.suffix.lower() not in SUPPORTED_FORMATS:
            return None
        return resolved

    candidates = [
        "logo.png",
        "logo.jpg",
        "logo.jpeg",
        "logo.webp",
        "logo.svg",
        "favicon-source.png",
        "favicon-source.jpg",
        "favicon-source.jpeg",
        "favicon-source.webp",
        "favicon-source.svg",
    ]
    for name in candidates:
        candidate = script_dir / name
        if candidate.exists():
            return candidate

    for ext in SUPPORTED_FORMATS:
        matches = sorted(script_dir.glob(f"*{ext}")) + sorted(script_dir.glob(f"*{ext.upper()}"))
        if matches:
            return matches[0]
    return None


prepare_rgba_image = pad_square
