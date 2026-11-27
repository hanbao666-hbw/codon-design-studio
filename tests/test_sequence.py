"""序列规范化、翻译与反向翻译。"""

from __future__ import annotations

import pytest

from codonopt.sequence import (
    SequenceError,
    gc_content,
    normalize_nt,
    normalize_protein,
    reverse_translate,
    translate,
)


def test_normalize_protein() -> None:
    assert normalize_protein(" mktay\n") == "MKTAY"
    assert normalize_protein("MKTAY*") == "MKTAY"


def test_normalize_protein_rejects_unknown_residue() -> None:
    with pytest.raises(SequenceError):
        normalize_protein("MKTX")
    with pytest.raises(SequenceError):
        normalize_protein("MK*AY")
    with pytest.raises(SequenceError):
        normalize_protein("   ")


def test_translate() -> None:
    assert translate("ATGGCTTAA") == "MA*"
    assert translate("ATG GCT") == "MA"


def test_translate_rejects_bad_length() -> None:
    with pytest.raises(SequenceError):
        translate("ATGG")


def test_translate_rejects_bad_base() -> None:
    with pytest.raises(SequenceError):
        translate("ATGNCX")


def test_reverse_translate() -> None:
    sets = reverse_translate("MWL")
    assert sets[0] == ("ATG",)
    assert sets[1] == ("TGG",)
    assert len(sets[2]) == 6


def test_gc_content() -> None:
    assert gc_content("GGCC") == 1.0
    assert gc_content("AATT") == 0.0
    assert gc_content("ATGC") == pytest.approx(0.5)


def test_normalize_nt_roundtrip() -> None:
    assert normalize_nt(" atg gct ") == "ATGGCT"
