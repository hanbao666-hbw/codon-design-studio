"""CAI / RSCU / 滑窗 GC 与 Biopython 的交叉验证。"""

from __future__ import annotations

import pytest

from codonopt.sequence import SequenceError
from codonopt.tables import AA_TO_CODONS, load_host
from codonopt.usage import cai, codon_counts, gc_windows, rscu


def _mixed_cds(protein: str, host, alternate: bool = True) -> str:
    """按频率排序，偶数位取最优、奇数位取次优，构造有区分度的 CDS。"""
    codons = []
    for index, amino_acid in enumerate(protein):
        family = sorted(AA_TO_CODONS[amino_acid], key=lambda c: (-host.frequency[c], c))
        codons.append(family[1] if alternate and index % 2 else family[0])
    return "".join(codons)


def test_cai_of_optimal_sequence_is_one() -> None:
    host = load_host("ecoli_k12")
    protein = "MKTAYIAKQRQISFVKSHFSRQ"
    nt = "".join(host.preferred(aa) for aa in protein)
    assert cai(nt, host) == pytest.approx(1.0)


def test_cai_matches_biopython() -> None:
    from Bio.SeqUtils import CodonAdaptationIndex

    host = load_host("ecoli_k12")
    protein = "MKTAYIAKQRQISFVKSHFSRQ"
    nt = _mixed_cds(protein, host)

    reference = CodonAdaptationIndex([])
    reference.update(host.weights)

    assert cai(nt, host) == pytest.approx(reference.calculate(nt), rel=1e-9, abs=1e-12)


def test_cai_penalizes_rare_codons() -> None:
    host = load_host("ecoli_k12")
    best = "CTG" * 8
    worst = "CTA" * 8
    assert cai(best, host) > cai(worst, host)


def test_cai_rejects_empty() -> None:
    with pytest.raises(SequenceError):
        cai("", "ecoli_k12")


def test_codon_counts() -> None:
    counts = codon_counts("ATGGCTATG")
    assert counts == {"ATG": 2, "GCT": 1}


def test_rscu_family_average() -> None:
    # 只用 CTG 时，家族内 RSCU 应等于家族大小 6
    values = rscu("CTGCTG")
    assert values["CTG"] == pytest.approx(6.0)
    # 三个不同同义密码子各一次时，RSCU 均为 1
    mixed = rscu("CTGCTACTC")
    assert mixed["CTG"] == pytest.approx(2.0)
    assert mixed["CTA"] == pytest.approx(2.0)


def test_gc_windows() -> None:
    values = gc_windows("GGCCAT", window=4)
    assert values == pytest.approx([1.0, 0.75, 0.5])
    assert gc_windows("AT", window=5) == []


def test_gc_windows_rejects_zero_window() -> None:
    with pytest.raises(ValueError):
        gc_windows("ATGC", window=0)
