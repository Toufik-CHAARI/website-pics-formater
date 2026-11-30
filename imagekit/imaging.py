from __future__ import annotations

from io import BytesIO

from PIL import Image

from imagekit.types import EncodedFile


def strip_metadata(image: Image.Image) -> Image.Image:
    """Copy pixels without EXIF / ICC baggage."""
    clean = Image.new(image.mode, image.size)
    clean.paste(image)
    return clean


def has_alpha(image: Image.Image) -> bool:
    if image.mode in ("RGBA", "LA"):
        extrema = image.getchannel("A").getextrema()
        return extrema[0] < 255
    if image.mode == "P" and "transparency" in image.info:
        return True
    return False


def to_rgba(image: Image.Image) -> Image.Image:
    if image.mode == "P":
        return image.convert("RGBA")
    if image.mode == "LA":
        return image.convert("RGBA")
    if image.mode == "RGB":
        return image.convert("RGBA")
    if image.mode != "RGBA":
        return image.convert("RGBA")
    return image


def to_rgb(image: Image.Image, background: tuple[int, int, int] = (255, 255, 255)) -> Image.Image:
    image = image.copy()
    if image.mode in ("RGBA", "LA", "P"):
        canvas = Image.new("RGB", image.size, background)
        if image.mode == "P":
            image = image.convert("RGBA")
        canvas.paste(image, mask=image.split()[-1] if image.mode in ("RGBA", "LA") else None)
        return canvas
    if image.mode != "RGB":
        return image.convert("RGB")
    return image


def pad_square(image: Image.Image) -> Image.Image:
    rgba = to_rgba(image)
    side = max(rgba.width, rgba.height)
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    offset = ((side - rgba.width) // 2, (side - rgba.height) // 2)
    square.paste(rgba, offset, rgba)
    return square


def resize_to_width(image: Image.Image, width: int) -> Image.Image | None:
    if image.width <= width:
        return None
    height = round(image.height * (width / image.width))
    return image.resize((width, max(height, 1)), Image.Resampling.LANCZOS)


def fit_inside(image: Image.Image, box: tuple[int, int]) -> Image.Image:
    fitted = image.copy()
    fitted.thumbnail(box, Image.Resampling.LANCZOS)
    return fitted


def encode_bytes(image: Image.Image, fmt: str, quality: int = 80) -> bytes:
    fmt = fmt.upper()
    buffer = BytesIO()
    save_kwargs: dict = {}

    if fmt == "JPEG":
        image = to_rgb(image)
        save_kwargs = {"format": "JPEG", "quality": quality, "optimize": True, "progressive": True}
    elif fmt == "WEBP":
        save_kwargs = {"format": "WEBP", "quality": quality, "method": 6}
    elif fmt == "AVIF":
        image = to_rgb(image)
        save_kwargs = {"format": "AVIF", "quality": quality, "method": 6}
    elif fmt == "PNG":
        save_kwargs = {"format": "PNG", "optimize": True}
    elif fmt == "ICO":
        save_kwargs = {
            "format": "ICO",
            "sizes": [(16, 16), (32, 32), (48, 48)],
        }
    else:
        raise ValueError(f"Unsupported encode format: {fmt}")

    image.save(buffer, **save_kwargs)
    return buffer.getvalue()


def encoded_file(name: str, image: Image.Image, fmt: str, quality: int = 80) -> EncodedFile:
    data = encode_bytes(image, fmt, quality)
    return EncodedFile(name=name, data=data, width=image.width, height=image.height, format=fmt.upper())
