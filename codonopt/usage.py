"""密码子使用指标：CAI、RSCU、密码子计数。"""

from __future__ import annotations

from math import exp, log

from .sequence import normalize_nt
from .tables import AA_TO_CODONS, STOP_CODONS, Host

# 单密码子氨基酸（M、W）的相对适应度恒为 1，按 Sharp & Li 原文不计入 CAI
SINGLE_CODON_AMINO_ACIDS = frozenset("MW")


def codon_counts(nt: str) -> dict[str, int]:
    """统计密码子出现次数。"""
    nt = normalize_nt(nt)
    counts: dict[str, int] = {}
    for i in range(0, len(nt), 3):
        codon = nt[i : i + 3]
        counts[codon] = counts.get(codon, 0) + 1
    return counts


def cai(nt: str, host: Host | str) -> float:
    """密码子适应指数（Sharp & Li, 1987）。

    只统计多密码子氨基酸；终止密码子与 M/W 不计入。
    若序列中没有任何可统计的密码子，返回 0.0。
    """
    from .tables import load_host

    host_obj = load_host(host) if isinstance(host, str) else host
    nt = normalize_nt(nt)
    weights = host_obj.weights

    logs: list[float] = []
    for i in range(0, len(nt), 3):
        codon = nt[i : i + 3]
        if codon in STOP_CODONS:
            continue
        if codon[0:3] in STOP_CODONS:  # pragma: no cover - 冗余保护
            continue
        amino_acid = _amino_acid(codon)
        if amino_acid in SINGLE_CODON_AMINO_ACIDS:
            continue
        logs.append(log(weights[codon]))
    if not logs:
        return 0.0
    return exp(sum(logs) / len(logs))


def rscu(nt: str) -> dict[str, float]:
    """相对同义密码子使用度。

    RSCU_c = X_c * n / Σ_syn X，其中 n 为该家族的同义密码子个数。
    该指标只依赖序列本身，与宿主无关；家族内计数全为 0 时返回 0.0。
    """
    counts = codon_counts(nt)
    result: dict[str, float] = {}
    for codons in AA_TO_CODONS.values():
        total = sum(counts.get(c, 0) for c in codons)
        for codon in codons:
            if total == 0:
                result[codon] = 0.0
            else:
                result[codon] = counts.get(codon, 0) * len(codons) / total
    for codon in STOP_CODONS:
        result[codon] = 0.0
    return result


def gc_windows(nt: str, window: int) -> list[float]:
    """逐位滑动窗口的 GC 含量，窗口起点从 0 到 len(nt)-window。"""
    nt = "".join(nt.split()).upper()
    if window <= 0:
        raise ValueError("窗口长度必须为正")
    if len(nt) < window:
        return []
    flags = [1 if base in "GC" else 0 for base in nt]
    current = sum(flags[:window])
    values = [current / window]
    for end in range(window, len(nt)):
        current += flags[end] - flags[end - window]
        values.append(current / window)
    return values


def _amino_acid(codon: str) -> str:
    from .tables import GENETIC_CODE

    return GENETIC_CODE[codon]
