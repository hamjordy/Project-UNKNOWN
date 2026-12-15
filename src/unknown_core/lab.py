import ast
import json
import tomllib
from pathlib import PurePosixPath


def validate_files(files: list[dict]) -> dict:
    """Static checks only: submitted source is never imported or executed."""
    findings = []
    for item in files:
        path = PurePosixPath(item["path"])
        suffix = path.suffix.lower()
        try:
            if suffix == ".py":
                ast.parse(item["content"], filename=str(path))
            elif suffix == ".json":
                json.loads(item["content"])
            elif suffix == ".toml":
                tomllib.loads(item["content"])
            elif suffix == ".md":
                if not item["content"].strip():
                    raise ValueError("Markdown file is empty")
            else:
                findings.append({"path": str(path), "severity": "warning", "message": "No static validator is available for this file type."})
        except (SyntaxError, ValueError, tomllib.TOMLDecodeError) as exc:
            findings.append({"path": str(path), "severity": "error", "message": getattr(exc, "msg", None) or str(exc), "line": getattr(exc, "lineno", None)})
    errors = sum(x["severity"] == "error" for x in findings)
    warnings = sum(x["severity"] == "warning" for x in findings)
    return {"result": "failed" if errors else "passed", "files_checked": len(files), "error_count": errors, "warning_count": warnings, "findings": findings, "validator": "static-v1", "execution_status": "not_executed"}
