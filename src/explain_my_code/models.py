from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone


@dataclass(slots=True)
class FileDoc:
    path: str
    bytes_size: int
    line_count: int
    modified_epoch: float
    content_hash: str
    content: str
    symbols: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "FileDoc":
        return cls(**data)


@dataclass(slots=True)
class RepoIndex:
    root: str
    generated_at: str
    files: list[FileDoc]

    def to_dict(self) -> dict:
        return {
            "root": self.root,
            "generated_at": self.generated_at,
            "files": [f.to_dict() for f in self.files],
        }

    @classmethod
    def create(cls, root: str, files: list[FileDoc]) -> "RepoIndex":
        return cls(
            root=root,
            generated_at=datetime.now(timezone.utc).isoformat(),
            files=files,
        )

    @classmethod
    def from_dict(cls, data: dict) -> "RepoIndex":
        files = [FileDoc.from_dict(item) for item in data.get("files", [])]
        return cls(
            root=data.get("root", ""),
            generated_at=data.get("generated_at", ""),
            files=files,
        )

