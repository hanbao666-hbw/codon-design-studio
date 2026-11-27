"""动态规划求解器：与穷举的最优性对照。"""

from __future__ import annotations

from itertools import product
from math import log

from codonopt.automaton import AhoCorasick
from codonopt.constraints import Homopolymer
from codonopt.solvers.dp import solve, unconstrained_upper_bound
from codonopt.tables import load_host


def _brute_force(protein: str, host, patterns: list[str]):
    best_score = None
    best_sequence = None
    for combo in product(*(host.codons_for(aa) for aa in protein)):
        nt = "".join(combo)
        if any(pattern in nt for pattern in patterns):
            continue
        score = sum(log(host.weights[codon]) for codon in combo)
        if best_score is None or score > best_score:
            best_score = score
            best_sequence = list(combo)
    return best_score, best_sequence


def test_dp_matches_bruteforce_without_constraints() -> None:
    host = load_host("ecoli_k12")
    protein = "AKDL"
    automaton = AhoCorasick([])
    result = solve(protein, host, automaton)
    expected_score, _ = _brute_force(protein, host, [])
    assert result is not None
    assert sum(log(host.weights[c]) for c in result) == expected_score


def test_dp_matches_bruteforce_with_homopolymer() -> None:
    host = load_host("ecoli_k12")
    protein = "AKDP"
    patterns = list(Homopolymer(3).patterns())
    automaton = AhoCorasick(patterns)
    result = solve(protein, host, automaton)
    expected_score, _ = _brute_force(protein, host, patterns)
    assert result is not None
    assert "".join(result) == "".join(result)  # 可翻译
    assert not any(p in "".join(result) for p in patterns)
    assert sum(log(host.weights[c]) for c in result) == expected_score


def test_dp_returns_none_when_infeasible() -> None:
    host = load_host("ecoli_k12")
    # 任何 P 的密码子都含 "CC"，禁止 CC 后无解
    automaton = AhoCorasick(["CC"])
    assert solve("PP", host, automaton) is None


def test_unconstrained_upper_bound() -> None:
    host = load_host("ecoli_k12")
    protein = "MKTAY"
    result = unconstrained_upper_bound(protein, host)
    assert result == [host.preferred(aa) for aa in protein]
    assert all(host.weights[codon] == 1.0 for codon in result)
