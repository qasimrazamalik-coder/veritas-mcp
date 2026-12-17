"""Verify release receipt claims against a trusted, approved local manifest."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat

MAX_JSON = 64 * 1024
MAX_FILE = 4 * 1024 * 1024
COMMIT = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
DIGEST = re.compile(r"[0-9a-f]{64}")
IDENT = re.compile(r"[A-Z][A-Z0-9_-]{0,63}")
SEGMENT = re.compile(r"[A-Za-z0-9_.-]{1,100}")

def read(root, name, limit):
    parts = name.split("/")
    if len(parts) > 12 or any(not SEGMENT.fullmatch(p) or p in (".", "..") for p in parts):
        raise ValueError("invalid relative path")
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for p in parts[:-1]:
            child = os.open(p, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        child = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        with os.fdopen(child, "rb") as s:
            info = os.fstat(s.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
                raise ValueError("non-regular or oversized file")
            data = s.read(limit + 1)
            if len(data) > limit:
                raise ValueError("oversized file")
            return data
    finally:
        os.close(fd)

def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result

def parse(root, name):
    document = json.loads(read(root, name, MAX_JSON).decode("utf-8"), object_pairs_hook=unique)
    if not isinstance(document, dict) or set(document) != {"commit", "checks"}:
        raise ValueError("invalid document schema")
    sha, entries = document["commit"], document["checks"]
    if not isinstance(sha, str) or not COMMIT.fullmatch(sha):
        raise ValueError("invalid commit")
    if not isinstance(entries, list) or not 1 <= len(entries) <= 32:
        raise ValueError("invalid check count")
    result = {}
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"id","file","sha256"}:
            raise ValueError("invalid check schema")
        ident, path, digest = (entry[k] for k in ("id","file","sha256"))
        if not all(isinstance(v, str) for v in (ident,path,digest)):
            raise ValueError("invalid check field")
        if not IDENT.fullmatch(ident) or ident in result or not DIGEST.fullmatch(digest):
            raise ValueError("invalid or duplicate check")
        result[ident] = (path, digest)
    return sha, result

def verify(root, expected, manifest="manifest.json", receipt="receipt.json"):
    def report(status, detail):
        return {"status": status, "detail": detail}
    if not isinstance(expected, str) or not COMMIT.fullmatch(expected):
        return report("fail", "Provide a full lowercase Git object ID.")
    try:
        for name in (manifest, receipt):
            if not isinstance(name, str):
                raise ValueError("invalid document filename")
        msha, wanted = parse(root, manifest)
        rsha, claimed = parse(root, receipt)
        if msha != expected or rsha != expected:
            return report("stale", "Manifest or receipt is not for the expected commit.")
        if wanted.keys() - claimed.keys():
            return report("missing", "Missing acceptance IDs: " + ", ".join(sorted(wanted.keys() - claimed.keys())))
        if wanted != claimed:
            return report("fail", "Receipt checks differ from the approved manifest.")
        missing, mismatch = [], []
        for ident, (path, digest) in sorted(wanted.items()):
            try:
                data = read(root, path, MAX_FILE)
            except FileNotFoundError:
                missing.append(ident)
                continue
            if hashlib.sha256(data).hexdigest() != digest:
                mismatch.append(ident)
        if mismatch:
            return report("fail", "Hash mismatch: " + ", ".join(mismatch))
        if missing:
            return report("missing", "Missing files for: " + ", ".join(missing))
        return report("pass", f"Verified {len(wanted)} declared evidence checks.")
    except FileNotFoundError:
        return report("missing", "Manifest or receipt not found.")
    except (OSError, ValueError, RecursionError):
        return report("fail", "Invalid JSON, path, file type, size, or permissions.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--manifest", default="manifest.json")
    parser.add_argument("--receipt", default="receipt.json")
    a = parser.parse_args()
    result = verify(a.root, a.commit, a.manifest, a.receipt)
    print(json.dumps(result, sort_keys=True))
    return {"pass":0, "fail":1, "stale":2, "missing":3}[result["status"]]

if __name__ == "__main__":
    raise SystemExit(main())
