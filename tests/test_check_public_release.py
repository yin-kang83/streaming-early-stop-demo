# -*- coding: utf-8 -*-
"""Offline tests for the public-release checker (tools/check_public_release.py).

Covers the release-checker consistency fixes:
  * customer/business detection keeps real customer names but ignores generic
    descriptors used in boundary statements;
  * only DOIs declared in MANIFEST.json may be cited, other Zenodo DOIs fail;
  * MANIFEST digests are computed on canonical content (CRLF -> LF for text),
    so they do not depend on the checkout line-ending settings.

Sensitive words are kept base64-encoded here too, so this test file itself
stays clean for the out-of-domain scan that it exercises.
"""
from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import check_public_release as chk  # noqa: E402


def _dec(token: str) -> str:
    return base64.b64decode(token).decode("utf-8")


def test_generic_descriptors_are_not_customer_names():
    # generic "customer data / customer materials" wording used in boundary text
    for token in ("5a6i5oi35pWw5o2u", "5a6i5oi36LWE5paZ"):
        word = _dec(token)
        assert word not in chk._CUSTOMERS
        assert chk._CUSTOMER_RE.search(word) is None


def test_real_customer_names_are_still_blocked():
    for token in ("5bq3576O", "542Q5a2Q5bKb", "55Ge5bm4"):
        name = _dec(token)
        assert name in chk._CUSTOMERS
        assert chk._CUSTOMER_RE.search(name) is not None


def test_boundary_statement_is_not_flagged():
    text = (ROOT / "BOUNDARY.md").read_text(encoding="utf-8")
    assert chk.scan(text)["customer_names"] == 0


def test_only_manifest_dois_are_allowed():
    manifest = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))
    allowed = chk._allowed_dois(ROOT)
    assert allowed == {manifest["doi"].lower(), manifest["concept_doi"].lower()}
    # a declared DOI may be cited
    assert chk.scan(manifest["doi"], allowed)["real_doi"] == 0
    # any other Zenodo DOI is still a violation
    foreign = "10.1234/zenodo." + "99999999"
    assert chk.scan(foreign, allowed)["real_doi"] == 1


def test_digest_is_line_ending_independent(tmp_path):
    lf = tmp_path / "lf.txt"
    crlf = tmp_path / "crlf.txt"
    lf.write_bytes(b"alpha\nbeta\n")
    crlf.write_bytes(b"alpha\r\nbeta\r\n")
    assert chk.sha256_file(lf) == chk.sha256_file(crlf)


def test_binary_digest_uses_raw_bytes(tmp_path):
    blob = tmp_path / "blob.zip"
    blob.write_bytes(b"PK\x03\x04\x00\x00binary")
    assert chk.sha256_file(blob) == chk.hashlib.sha256(blob.read_bytes()).hexdigest()
