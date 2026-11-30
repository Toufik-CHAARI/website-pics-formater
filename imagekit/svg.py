from __future__ import annotations

from io import BytesIO

from PIL import Image

_CAIRO_ERROR = (
    "SVG support needs CairoSVG. On macOS run `brew install cairo`, "
    "then `pip install cairosvg` in this project's virtualenv."
)


def cairo_available() -> bool:
    try:
        import cairosvg  # noqa: F401

        return True
    except (ImportError, OSError):
        return False


def cairo_error_message() -> str:
    try:
        import cairosvg  # noqa: F401

        return ""
    except ImportError:
        return _CAIRO_ERROR
    except OSError as exc:
        return f"{_CAIRO_ERROR} ({exc})"


def rasterize_svg(data: bytes, output_width: int | None = 2048) -> Image.Image:
    """Rasterize SVG bytes to an RGBA Pillow image."""
    if not cairo_available():
        raise RuntimeError(cairo_error_message())

    import cairosvg

    png_bytes = cairosvg.svg2png(bytestring=data, output_width=output_width)
    image = Image.open(BytesIO(png_bytes))
    image.load()
    return image.convert("RGBA")
