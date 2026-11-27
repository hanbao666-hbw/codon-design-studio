"""基于禁用模式的约束：同聚物、限制性酶切位点、内部 SD 序列。

这些约束只依赖长度有界的核苷酸窗口，因此可以用 Aho-Corasick 自动机
压缩为有限状态，交给精确 DP 求解。
"""

from __future__ import annotations

import itertools
import re

from .base import Constraint, Violation

IUPAC: dict[str, str] = {
    "A": "A", "C": "C", "G": "G", "T": "T",
    "R": "AG", "Y": "CT", "S": "GC", "W": "AT",
    "K": "GT", "M": "AC", "B": "CGT", "D": "AGT",
    "H": "ACT", "V": "ACG", "N": "ACGT",
}

# 常用 II 型限制性内切酶（识别位点无必需侧翼序列）
RESTRICTION_SITES: dict[str, str] = {
    "EcoRI": "GAATTC", "BamHI": "GGATCC", "HindIII": "AAGCTT",
    "XhoI": "CTCGAG", "NotI": "GCGGCCGC", "NdeI": "CATATG",
    "XbaI": "TCTAGA", "SalI": "GTCGAC", "PstI": "CTGCAG",
    "KpnI": "GGTACC", "SacI": "GAGCTC", "SmaI": "CCCGGG",
    "AgeI": "ACCGGT", "NcoI": "CCATGG", "NheI": "GCTAGC",
    "SpeI": "ACTAGT", "BglII": "AGATCT", "EcoRV": "GATATC",
    "ClaI": "ATCGAT", "HpaI": "GTTAAC", "MluI": "ACGCGT",
    "AflII": "CTTAAG", "AscI": "GGCGCGCC", "PacI": "TTAATTAA",
    "PmeI": "GTTTAAAC", "SspI": "AATATT", "ScaI": "AGTACT",
    "StuI": "AGGCCT", "SnaBI": "TACGTA", "BstBI": "TTCGAA",
}

# E. coli 内部 Shine-Dalgarno 类似序列（16S rRNA 3' 端 CCUCCU 的互补）
INTERNAL_SD: dict[str, str] = {
    "sd_aggagg": "AGGAGG",
    "sd_ggagg": "GGAGG",
    "sd_aggag": "AGGAG",
}


def expand_iupac(pattern: str) -> list[str]:
    """把含 IUPAC 简并碱基的模式展开为具体序列。"""
    pattern = pattern.upper()
    choices = [IUPAC[ch] for ch in pattern]
    return ["".join(combo) for combo in itertools.product(*choices)]


class Homopolymer(Constraint):
    """禁止长度达到 ``max_run`` 的单碱基连续重复。"""

    def __init__(self, max_run: int = 5) -> None:
        if max_run < 2:
            raise ValueError("max_run 至少为 2")
        self.max_run = max_run
        self.name = "homopolymer"

    def patterns(self) -> tuple[str, ...]:
        return tuple(base * self.max_run for base in "ACGT")

    def check(self, nt: str) -> list[Violation]:
        violations: list[Violation] = []
        for base in "ACGT":
            for match in re.finditer(f"{base}{{{self.max_run},}}", nt):
                violations.append(
                    Violation(
                        self.name,
                        match.start(),
                        f"{match.group()} 长度 {len(match.group())} ≥ {self.max_run}",
                    )
                )
        return violations

    def __repr__(self) -> str:
        return f"Homopolymer(max_run={self.max_run})"


class ForbiddenPatterns(Constraint):
    """一组禁用模式（支持 IUPAC 简并），报告命中的模式标签。"""

    def __init__(self, name: str, raw: dict[str, str]) -> None:
        self.name = name
        self._raw = dict(raw)
        self._expanded = {label: expand_iupac(p) for label, p in raw.items()}
        self._lookup: dict[str, str] = {
            seq: label for label, seqs in self._expanded.items() for seq in seqs
        }
        self._patterns = tuple(sorted(self._lookup))
        self._regex = (
            re.compile("(?=(" + "|".join(map(re.escape, self._patterns)) + "))")
            if self._patterns
            else None
        )

    def patterns(self) -> tuple[str, ...]:
        return self._patterns

    def check(self, nt: str) -> list[Violation]:
        if self._regex is None:
            return []
        return [
            Violation(self.name, match.start(), f"命中 {self._lookup[match.group(1)]}")
            for match in self._regex.finditer(nt)
        ]

    def labels(self) -> dict[str, str]:
        """返回 具体序列 -> 标签 的映射，便于报告解释。"""
        return dict(self._lookup)

    def __repr__(self) -> str:
        return f"ForbiddenPatterns(name={self.name!r}, n={len(self._patterns)})"


def restriction_sites(enzymes: list[str] | None = None) -> ForbiddenPatterns:
    """构建限制性酶切位点约束，默认覆盖常用酶集合。"""
    selected = (
        {name: RESTRICTION_SITES[name] for name in enzymes} if enzymes else RESTRICTION_SITES
    )
    return ForbiddenPatterns("restriction_site", selected)


def internal_sd_sites() -> ForbiddenPatterns:
    """构建内部 Shine-Dalgarno 类似序列约束。"""
    return ForbiddenPatterns("internal_sd", INTERNAL_SD)
