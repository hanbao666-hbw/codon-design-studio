"""端到端设计流程。"""

from __future__ import annotations

import pytest

from codonopt.constraints import GlobalGC, Homopolymer, restriction_sites
from codonopt.sequence import translate
from codonopt.solvers import InfeasibleError, design

PROTEIN = "MKTAYIAKQRQISFVKSHFSRQDILDLWIYHTQGYFP"


def test_design_is_feasible_and_translates() -> None:
    result = design(PROTEIN, host="ecoli_k12", seed=1)
    assert result.feasible, result.violations
    assert translate(result.nt) == PROTEIN + "*"
    assert 0.40 - 1e-9 <= result.gc <= 0.60 + 1e-9
    assert result.cai > 0.5


def test_design_avoids_restriction_sites() -> None:
    result = design(PROTEIN, seed=3)
    assert restriction_sites().check(result.nt) == []


def test_design_is_reproducible() -> None:
    first = design(PROTEIN, seed=7)
    second = design(PROTEIN, seed=7)
    assert first.nt == second.nt


def test_design_respects_custom_gc_range() -> None:
    constraints = [GlobalGC(0.45, 0.50), Homopolymer(5)]
    result = design(PROTEIN, constraints=constraints, seed=2)
    assert result.feasible
    assert 0.45 - 1e-9 <= result.gc <= 0.50 + 1e-9


def test_design_raises_when_infeasible() -> None:
    with pytest.raises(InfeasibleError):
        design("PP", constraints=[Homopolymer(2)])


def test_design_without_stop() -> None:
    result = design("MKTAY", add_stop=False, seed=0)
    assert translate(result.nt) == "MKTAY"


def test_human_host_works() -> None:
    result = design(PROTEIN, host="h_sapiens", seed=0)
    assert result.host == "h_sapiens"
    assert result.feasible
