from __future__ import annotations

from dataclasses import dataclass


@dataclass
class EncodedFile:
    name: str
    data: bytes
    width: int
    height: int
    format: str

    @property
    def size(self) -> int:
        return len(self.data)
