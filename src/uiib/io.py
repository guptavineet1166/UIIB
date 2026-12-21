"""Read-only source readers for JSON, JSONL and Parquet."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterator


def iter_source_records(path: str | Path) -> Iterator[dict[str, Any]]:
    source = Path(path)
    suffix = source.suffix.lower()
    if suffix == ".jsonl":
        with source.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError(f"{source}:{line_number}: expected a JSON object")
                yield value
        return
    if suffix == ".json":
        value = json.loads(source.read_text(encoding="utf-8"))
        if isinstance(value, list):
            for index, item in enumerate(value):
                if not isinstance(item, dict):
                    raise ValueError(f"{source}[{index}]: expected a JSON object")
                yield item
        elif isinstance(value, dict):
            yield value
        else:
            raise ValueError(f"{source}: expected a JSON object or array")
        return
    if suffix in {".parquet", ".pq"}:
        try:
            import pyarrow.parquet as pq
        except ImportError as exc:
            raise RuntimeError("Parquet support requires: pip install 'uiib[parquet]'") from exc
        parquet = pq.ParquetFile(source)
        for batch in parquet.iter_batches():
            for row in batch.to_pylist():
                yield row
        return
    raise ValueError(f"unsupported source format: {suffix}; use .json, .jsonl or .parquet")


def sha256_file(path: str | Path, chunk_size: int = 4 * 1024 * 1024) -> str:
    """Compute a byte-level SHA-256 without loading the entire source file into memory."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()
