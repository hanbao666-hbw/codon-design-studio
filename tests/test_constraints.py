"""各类约束的检测行为。"""

from __future__ import annotations

import pytest

from codonopt.constraints import (
    GlobalGC,
    Homopolymer,
    WindowGC,
    default_constraints,
    internal_sd_sites,
    restriction_sites,
)
from codonopt.constraints.patterns import ForbiddenPatterns, expand_iupac


def test_global_gc_ok_and_violation() -> None:
    assert GlobalGC(0.4, 0.6).check("GGCCATAT") == []
    violations = GlobalGC(0.4, 0.6).check("GGGGGGGG")
    assert len(violations) == 1
    assert violations[0].rule == "global_gc"


def test_invalid_gc_range() -> None:
    with pytest.raises(ValueError):
        GlobalGC(0.7, 0.3)


def test_window_gc_detects_low_window() -> None:
    constraint = WindowGC(window=4, low=0.5, high=1.0)
    violations = constraint.check("AAAA")
    assert len(violations) == 1
    assert violations[0].position == 0


def test_homopolymer_patterns_and_check() -> None:
    constraint = Homopolymer(4)
    assert set(constraint.patterns()) == {"AAAA", "CCCC", "GGGG", "TTTT"}
    assert constraint.check("ACGTACGT") == []
    assert len(constraint.check("AAAT")) == 0
    hits = constraint.check("GAAAAT")
    assert len(hits) == 1
    assert hits[0].position == 1


def test_iupac_expansion() -> None:
    assert expand_iupac("GANTC") == ["GAATC", "GACTC", "GAGTC", "GATTC"]
    assert expand_iupac("ACGT") == ["ACGT"]


def test_forbidden_patterns_with_iupac() -> None:
    constraint = ForbiddenPatterns("test", {"enz": "GANTC"})
    assert len(constraint.patterns()) == 4
    hits = constraint.check("TTGATTCAA")
    assert len(hits) == 1
    assert "enz" in hits[0].detail


def test_restriction_sites() -> None:
    constraint = restriction_sites(["EcoRI", "BamHI"])
    assert set(constraint.patterns()) == {"GAATTC", "GGATCC"}
    assert len(constraint.check("GGATCC")) == 1
    assert constraint.check("GGATCT") == []


def test_internal_sd() -> None:
    constraint = internal_sd_sites()
    assert len(constraint.check("AGGAGG")) >= 1
    assert constraint.check("ACGTACGT") == []


def test_default_constraints_composition() -> None:
    constraints = default_constraints()
    names = [c.name for c in constraints]
    assert "global_gc" in names
    assert "window_gc" in names
    assert "homopolymer" in names
    assert "restriction_site" in names
    assert "internal_sd" not in names
