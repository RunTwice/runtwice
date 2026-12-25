"""Match a trusted preparation record to a source selection and two content hashes."""
import hashlib
from . import _parse
from .identity import read


def _check_selection(pins, record, prefix):
    if not isinstance(pins, dict) or not isinstance(record, dict):
        raise ValueError(f"{prefix} invalid source information")
    revision = pins.get("revision")
    if not isinstance(revision, str) or not revision or revision.lower() != record.get("revision"):
        raise ValueError(f"{prefix} revision mismatch")
    roots = pins.get("paths")
    files = record.get("files")
    if (not isinstance(roots, list) or not roots or not all(isinstance(p, str) and p for p in roots)
            or not isinstance(files, list) or not files):
        raise ValueError(f"{prefix} missing selected paths")
    unmatched = set(roots)
    selected = set(roots)
    for item in files:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            raise ValueError(f"{prefix} invalid file record")
        parts = item["path"].split("/")
        matches = {"/".join(parts[:i]) for i in range(1, len(parts)+1)} & selected
        if not matches:
            raise ValueError(f"{prefix} unexpected source path")
        unmatched.difference_update(matches)
    if unmatched:
        raise ValueError(f"{prefix} missing selected paths")


def check_pair(root, pair, hashes):
    declared = read(root / "sources.json")
    receipt = read(pair / "provenance.json")
    spec, record = _parse(declared), _parse(receipt)
    if not isinstance(spec, dict) or not isinstance(record, dict):
        raise ValueError("invalid source pins or preparation record")
    dependencies = spec.get("dependencies", {})
    if not isinstance(dependencies, dict):
        raise ValueError("invalid pinned dependencies")
    result = {"sources_sha256": hashlib.sha256(declared).hexdigest(),
              "receipt_sha256": hashlib.sha256(receipt).hexdigest()}
    for side in ("before", "after"):
        data = record.get(side)
        _check_selection(dict(revision=spec.get(side), paths=spec.get("paths")), data, side)
        if data.get("sha256") != hashes[side]:
            raise ValueError(f"{side} content differs from prepared tree")
        deps = data.get("dependencies", {})
        if not isinstance(deps, dict) or deps.keys() != dependencies.keys():
            raise ValueError(f"{side} dependency set mismatch")
        for name, pin in dependencies.items():
            _check_selection(pin, deps[name], f"{side}/{name}")
        result[side] = data["revision"]
    return result
