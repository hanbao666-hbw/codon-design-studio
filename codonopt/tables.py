"""密码子表与宿主密码子使用频率。

数据来源：Kazusa 密码子使用数据库（https://www.kazusa.or.jp/codon/）。
CSV 由 ``scripts/fetch_codon_tables.py`` 生成，每个氨基酸的同义密码子频率之和为 1。
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data" / "codon_usage"

# 标准遗传密码（NCBI 表 1）
GENETIC_CODE: dict[str, str] = {
    "TTT": "F", "TTC": "F", "TTA": "L", "TTG": "L",
    "CTT": "L", "CTC": "L", "CTA": "L", "CTG": "L",
    "ATT": "I", "ATC": "I", "ATA": "I", "ATG": "M",
    "GTT": "V", "GTC": "V", "GTA": "V", "GTG": "V",
    "TCT": "S", "TCC": "S", "TCA": "S", "TCG": "S",
    "CCT": "P", "CCC": "P", "CCA": "P", "CCG": "P",
    "ACT": "T", "ACC": "T", "ACA": "T", "ACG": "T",
    "GCT": "A", "GCC": "A", "GCA": "A", "GCG": "A",
    "TAT": "Y", "TAC": "Y", "TAA": "*", "TAG": "*",
    "CAT": "H", "CAC": "H", "CAA": "Q", "CAG": "Q",
    "AAT": "N", "AAC": "N", "AAA": "K", "AAG": "K",
    "GAT": "D", "GAC": "D", "GAA": "E", "GAG": "E",
    "TGT": "C", "TGC": "C", "TGA": "*", "TGG": "W",
    "CGT": "R", "CGC": "R", "CGA": "R", "CGG": "R",
    "AGT": "S", "AGC": "S", "AGA": "R", "AGG": "R",
    "GGT": "G", "GGC": "G", "GGA": "G", "GGG": "G",
}

STOP_CODONS: tuple[str, ...] = ("TAA", "TAG", "TGA")
AMINO_ACIDS: str = "ACDEFGHIKLMNPQRSTVWY"

# 相对适应度下限：避免 0 频率密码子造成 log(0)
W_MIN: float = 1e-3

AA_TO_CODONS: dict[str, tuple[str, ...]] = {}
for _codon, _aa in GENETIC_CODE.items():
    if _aa != "*":
        AA_TO_CODONS.setdefault(_aa, []).append(_codon)
AA_TO_CODONS = {aa: tuple(sorted(codons)) for aa, codons in AA_TO_CODONS.items()}

HOST_LABELS: dict[str, str] = {
    "ecoli_k12": "Escherichia coli K-12",
    "ecoli_b": "Escherichia coli B",
    "s_cerevisiae": "Saccharomyces cerevisiae",
    "h_sapiens": "Homo sapiens",
}

HOST_ALIASES: dict[str, str] = {
    "ecoli": "ecoli_k12",
    "e_coli": "ecoli_k12",
    "k12": "ecoli_k12",
    "yeast": "s_cerevisiae",
    "human": "h_sapiens",
}


@dataclass(frozen=True)
class Host:
    """一个宿主的密码子使用偏好。"""

    key: str
    label: str
    frequency: dict[str, float]

    def codons_for(self, amino_acid: str) -> tuple[str, ...]:
        """返回该氨基酸的同义密码子；``*`` 返回三个终止密码子。"""
        if amino_acid == "*":
            return STOP_CODONS
        try:
            return AA_TO_CODONS[amino_acid]
        except KeyError:
            raise ValueError(f"非法氨基酸残基: {amino_acid!r}") from None

    def preferred(self, amino_acid: str) -> str:
        """返回该氨基酸使用频率最高的密码子（并列时取字典序最小）。"""
        return max(self.codons_for(amino_acid), key=lambda c: (self.frequency[c], c))

    @property
    def weights(self) -> dict[str, float]:
        """相对适应度 w = f(codon) / max f(同义家族)，终止密码子记为 0。"""
        return _weights(self.key)


@cache
def _weights(host_key: str) -> dict[str, float]:
    host = load_host(host_key)
    weights: dict[str, float] = {}
    for codons in AA_TO_CODONS.values():
        best = max(host.frequency[c] for c in codons)
        for codon in codons:
            weights[codon] = max(host.frequency[codon], W_MIN) / best
    for codon in STOP_CODONS:
        weights[codon] = 0.0
    return weights


def _check_table(key: str, frequency: dict[str, float]) -> None:
    missing = set(GENETIC_CODE) - set(frequency)
    if missing:
        raise ValueError(f"{key} 缺失密码子: {sorted(missing)}")
    for amino_acid, codons in AA_TO_CODONS.items():
        total = sum(frequency[c] for c in codons)
        if abs(total - 1.0) > 1e-9:
            raise ValueError(f"{key} 中 {amino_acid} 的频率之和为 {total:.6f}，应为 1")


@cache
def load_host(name: str) -> Host:
    """按名称或别名加载宿主密码子使用表。"""
    key = HOST_ALIASES.get(name.lower(), name.lower())
    if key not in HOST_LABELS:
        raise ValueError(f"未知宿主: {name!r}，可选: {', '.join(HOST_LABELS)}")
    path = DATA_DIR / f"{key}.csv"
    if not path.exists():
        raise FileNotFoundError(f"缺少密码子表: {path}，请运行 scripts/fetch_codon_tables.py")
    with path.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    frequency = {row["codon"].strip().upper(): float(row["frequency"]) for row in rows}
    # Kazusa 原始数据保留两位小数，家族内求和可能为 0.99/1.01；
    # 相对适应度 w = f/fmax 对家族内缩放不变，因此重新归一化不改变任何下游结果。
    for codons in list(AA_TO_CODONS.values()) + [STOP_CODONS]:
        total = sum(frequency[c] for c in codons)
        if total <= 0:
            raise ValueError(f"{key} 中存在频率全为 0 的密码子家族: {codons}")
        for codon in codons:
            frequency[codon] /= total
    _check_table(key, frequency)
    return Host(key=key, label=HOST_LABELS[key], frequency=frequency)


def available_hosts() -> list[Host]:
    """返回所有随包分发的宿主。"""
    return [load_host(key) for key in HOST_LABELS]
