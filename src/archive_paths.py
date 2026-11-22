"""Resolve legacy archive provenance against the same results tree after cloning."""
from pathlib import Path

ORIGINAL = Path("/home/hollyday/Projects/ccr-lite/results")

def archived_path(path, results):
    value = Path(path)
    if value.is_relative_to(ORIGINAL):
        relative = value.relative_to(ORIGINAL)
        if ".." in relative.parts:
            raise ValueError("Unexpected archive path")
        return Path(results).resolve() / relative
    return value
