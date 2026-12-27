#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 CAD & Reliability Group, DAUIN, Polytechnic of Turin
# SPDX-License-Identifier: MIT

import argparse
import hashlib
from pathlib import Path
import sys
import urllib.error
import urllib.request

# The table of the libraries is in constants.py, at the root of the repository.
# The root goes first in the path, so that the script runs without installing
# the tool and always reads the table of this checkout, not an installed copy.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from constants import LIBRARIES  # noqa: E402


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_and_install(tmp_path: Path, dest_path: Path, expected_sha256: str | None) -> None:
    if expected_sha256 is not None:
        actual = sha256_file(tmp_path)
        if actual != expected_sha256:
            tmp_path.unlink(missing_ok=True)
            raise ValueError(
                f"SHA-256 mismatch for {dest_path.name}: "
                f"expected {expected_sha256}, got {actual}"
            )
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path.replace(dest_path)


def download_file(url: str, dest_path: Path, expected_sha256: str | None) -> None:
    if dest_path.exists():
        if expected_sha256 is None or sha256_file(dest_path) == expected_sha256:
            print(f"[skip] {dest_path} (already present and valid)")
            return
        print(f"[re-download] {dest_path} (existing checksum mismatch)")

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")
    print(f"[download] {url} -> {dest_path}")
    try:
        urllib.request.urlretrieve(url, tmp_path)
        verify_and_install(tmp_path, dest_path, expected_sha256)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def raw_github_url(repo: str, commit: str, remote_path: str) -> str:
    return f"https://raw.githubusercontent.com/{repo}/{commit}/{remote_path}"


def fetch_libraries(selected: list[str], base_dir: Path) -> None:
    for name in selected:
        spec = LIBRARIES[name]
        dest_dir = base_dir / spec["dest_dir"]
        for entry in spec["files"]:
            url = raw_github_url(spec["repo"], spec["commit"], entry["remote"])
            dest_path = dest_dir / entry["local"]
            download_file(url, dest_path, entry["sha256"])


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download open-source Liberty cell libraries into Tech/."
    )
    parser.add_argument(
        "libraries",
        nargs="*",
        metavar="LIBRARY",
        help=(
            f"Libraries to download ({', '.join(LIBRARIES.keys())}). "
            "Default: all supported libraries."
        ),
    )
    args = parser.parse_args(argv)
    unknown = [lib for lib in args.libraries if lib not in LIBRARIES]
    if unknown:
        parser.error(
            f"invalid choice: {', '.join(unknown)} "
            f"(choose from {', '.join(LIBRARIES.keys())})"
        )
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    selected = args.libraries if args.libraries else list(LIBRARIES.keys())
    try:
        fetch_libraries(selected, Path("."))
    except (urllib.error.URLError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())