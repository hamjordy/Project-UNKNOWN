"""Safety checks for generated component drafts. Nothing is written to disk or executed."""

from pathlib import PurePosixPath

ALLOWED_SUFFIXES = {".py", ".md", ".json", ".toml"}


def validate_draft_files(files: list[dict]) -> list[dict]:
    seen: set[str] = set()
    total_bytes = 0
    validated = []
    for item in files:
        raw_path = item["path"]
        path = PurePosixPath(raw_path)
        if path.is_absolute() or ".." in path.parts or "\\" in raw_path or not path.parts:
            raise ValueError("File path must be a safe relative POSIX path")
        if raw_path in seen:
            raise ValueError("Duplicate file paths are not allowed")
        if path.suffix.lower() not in ALLOWED_SUFFIXES:
            raise ValueError("File extension is not allowed for creator drafts")
        if any(part.startswith(".") for part in path.parts):
            raise ValueError("Hidden and configuration directories are not allowed")
        seen.add(raw_path)
        total_bytes += len(item["content"].encode("utf-8"))
        if total_bytes > 50000:
            raise ValueError("Total draft content exceeds 50 KB")
        validated.append({"path": raw_path, "content": item["content"]})
    return validated
