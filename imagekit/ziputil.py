from __future__ import annotations

from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from imagekit.types import EncodedFile


def zip_files(files: list[EncodedFile]) -> bytes:
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        for item in files:
            archive.writestr(item.name, item.data)
    return buffer.getvalue()
