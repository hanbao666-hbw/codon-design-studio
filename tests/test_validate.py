"""独立校验器。"""

from __future__ import annotations

import pytest

from codonopt.constraints import GlobalGC, default_constraints
from codonopt.sequence import translate
from codonopt.solvers import design
from codonopt.tables import load_host
from codonopt.validate import validate_design

PROTEIN = "MKTAYIAKQRQISFVKSHFSRQ"


def test_validate_accepts_designed_sequence() -> None:
    result = design(PROTEIN, seed=5)
    report = validate_design(result.nt, PROTEIN, load_host("ecoli_k12"), default_constraints())
    assert report.ok
    assert report.translation_ok
    assert report.cai == pytest.approx(result.cai)


def test_validate_detects_wrong_protein() -> None:
    result = design(PROTEIN, seed=5)
    report = validate_design(result.nt, "MKT", load_host("ecoli_k12"))
    assert not report.ok
    assert not report.translation_ok
    assert report.violations[0].rule == "translation"


def test_validate_detects_gc_violation() -> None:
    nt = "GGCCGGCCGGCC"
    report = validate_design(nt, translate(nt)[:-1], load_host("ecoli_k12"), [GlobalGC(0.0, 0.5)])
    assert not report.ok
    assert any(v.rule == "global_gc" for v in report.violations)


def test_report_dict_shape() -> None:
    result = design(PROTEIN, seed=5)
    payload = result.as_dict()
    assert {"host", "cai", "gc", "feasible", "violations", "nt"} <= set(payload)
    assert isinstance(payload["violations"], list)
