"""密码子表与宿主频率的一致性。"""

from __future__ import annotations

import pytest

from codonopt.tables import (
    AA_TO_CODONS,
    GENETIC_CODE,
    HOST_LABELS,
    STOP_CODONS,
    available_hosts,
    load_host,
)


def test_genetic_code_is_complete() -> None:
    assert len(GENETIC_CODE) == 64
    assert set(GENETIC_CODE.values()) == set("ACDEFGHIKLMNPQRSTVWY") | {"*"}
    assert sum(1 for aa in GENETIC_CODE.values() if aa == "*") == 3
    assert set(STOP_CODONS) == {"TAA", "TAG", "TGA"}


def test_synonymous_families() -> None:
    assert len(AA_TO_CODONS) == 20
    assert AA_TO_CODONS["M"] == ("ATG",)
    assert AA_TO_CODONS["W"] == ("TGG",)
    assert len(AA_TO_CODONS["L"]) == 6
    assert len(AA_TO_CODONS["R"]) == 6
    assert sum(len(c) for c in AA_TO_CODONS.values()) == 61


@pytest.mark.parametrize("key", list(HOST_LABELS))
def test_host_frequencies_normalized(key: str) -> None:
    host = load_host(key)
    assert set(host.frequency) == set(GENETIC_CODE)
    for amino_acid, codons in AA_TO_CODONS.items():
        total = sum(host.frequency[c] for c in codons)
        assert abs(total - 1.0) < 1e-6, f"{key} {amino_acid} 频率和为 {total}"


@pytest.mark.parametrize("key", list(HOST_LABELS))
def test_weights_bounded(key: str) -> None:
    host = load_host(key)
    for amino_acid, codons in AA_TO_CODONS.items():
        best = host.preferred(amino_acid)
        assert host.weights[best] == pytest.approx(1.0)
        for codon in codons:
            assert 0.0 < host.weights[codon] <= 1.0 + 1e-12
    for stop in STOP_CODONS:
        assert host.weights[stop] == 0.0


def test_aliases() -> None:
    assert load_host("ecoli").key == "ecoli_k12"
    assert load_host("E_COLI").key == "ecoli_k12"
    assert load_host("yeast").key == "s_cerevisiae"
    assert load_host("human").key == "h_sapiens"


def test_unknown_host() -> None:
    with pytest.raises(ValueError):
        load_host("martian")


def test_available_hosts() -> None:
    hosts = available_hosts()
    assert {h.key for h in hosts} == set(HOST_LABELS)
