from __future__ import annotations

from imagekit.types import EncodedFile


def format_bytes(size: int) -> str:
    if size >= 1_048_576:
        return f"{size / 1_048_576:.2f} MB"
    if size >= 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size} B"


def picture_snippet(files: list[EncodedFile], alt: str = "", sizes: str = "(max-width: 640px) 100vw, 50vw") -> str:
    avif = [f for f in files if f.format == "AVIF"]
    webp = [f for f in files if f.format == "WEBP"]
    jpeg = [f for f in files if f.format == "JPEG"]
    fallback = jpeg[0] if jpeg else (webp[0] if webp else (avif[0] if avif else None))

    def srcset(items: list[EncodedFile]) -> str:
        parts = []
        for item in sorted(items, key=lambda x: x.width):
            descriptor = f"{item.width}w" if item.width else item.name
            parts.append(f"/{item.name} {descriptor}" if item.width else f"/{item.name}")
        return ",\n                  ".join(parts)

    lines = ["<picture>"]
    if avif:
        lines.append(
            f'  <source type="image/avif" srcset="{srcset(avif)}" sizes="{sizes}">'
        )
    if webp:
        lines.append(
            f'  <source type="image/webp" srcset="{srcset(webp)}" sizes="{sizes}">'
        )
    if fallback:
        lines.append(
            f'  <img src="/{fallback.name}" alt="{alt}" loading="lazy" '
            f'width="{fallback.width}" height="{fallback.height}">'
        )
    lines.append("</picture>")
    return "\n".join(lines)


def favicon_snippet() -> str:
    return """<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">"""


def og_snippet(filename: str, title: str = "", description: str = "", url: str = "") -> str:
    lines = [
        f'<meta property="og:image" content="/{filename}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
    ]
    if title:
        lines.insert(0, f'<meta property="og:title" content="{title}">')
    if description:
        lines.append(f'<meta property="og:description" content="{description}">')
    if url:
        lines.append(f'<meta property="og:url" content="{url}">')
    return "\n".join(lines)
