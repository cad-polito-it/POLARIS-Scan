# SPDX-FileCopyrightText: 2026 CAD & Reliability Group, DAUIN, Polytechnic of Turin
# SPDX-License-Identifier: MIT

from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import get_libs


def test_wrong_checksum_is_rejected_and_removed(tmp_path: Path):
    tmp_file = tmp_path / "library.lib.part"
    dest_file = tmp_path / "library.lib"
    tmp_file.write_bytes(b"fake library content")

    wrong_sha = "0" * 64
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        get_libs.verify_and_install(tmp_file, dest_file, wrong_sha)

    assert not tmp_file.exists()
    assert not dest_file.exists()


def test_valid_checksum_is_installed(tmp_path: Path):
    tmp_file = tmp_path / "library.lib.part"
    dest_file = tmp_path / "library.lib"
    tmp_file.write_bytes(b"valid library content")
    expected_sha = get_libs.sha256_file(tmp_file)

    get_libs.verify_and_install(tmp_file, dest_file, expected_sha)

    assert not tmp_file.exists()
    assert dest_file.exists()
    assert dest_file.read_bytes() == b"valid library content"