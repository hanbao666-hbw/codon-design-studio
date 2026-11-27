"""序列规范化、翻译与反向翻译。"""

from __future__ import annotations

from .tables import AA_TO_CODONS, AMINO_ACIDS, GENETIC_CODE

NT_ALPHABET = frozenset("ACGT")


class SequenceError(ValueError):
    """输入序列非法。"""


def normalize_protein(sequence: str) -> str:
    """去空白、转大写、去掉末尾终止符，并校验残基合法性。"""
    protein = "".join(sequence.split()).upper()
    if not protein:
        raise SequenceError("蛋白序列为空")
    protein = protein.removesuffix("*")
    illegal = sorted(set(protein) - set(AMINO_ACIDS))
    if illegal:
        raise SequenceError(
            f"蛋白序列包含不支持的残基: {''.join(illegal)}（仅支持 20 种标准氨基酸）"
        )
    if not protein:
        raise SequenceError("蛋白序列为空")
    return protein


def normalize_nt(sequence: str) -> str:
    """去空白、转大写，并校验长度与碱基合法性。"""
    nt = "".join(sequence.split()).upper()
    if not nt:
        raise SequenceError("核酸序列为空")
    illegal = sorted(set(nt) - NT_ALPHABET)
    if illegal:
        raise SequenceError(f"核酸序列包含非法碱基: {''.join(illegal)}")
    if len(nt) % 3 != 0:
        raise SequenceError(f"核酸序列长度 {len(nt)} 不是 3 的整数倍")
    return nt


def translate(nt: str) -> str:
    """按标准遗传密码翻译，终止密码子输出 ``*``。"""
    nt = normalize_nt(nt)
    return "".join(GENETIC_CODE[nt[i : i + 3]] for i in range(0, len(nt), 3))


def reverse_translate(protein: str) -> list[tuple[str, ...]]:
    """返回每个残基对应的同义密码子集合。"""
    protein = normalize_protein(protein)
    return [AA_TO_CODONS[aa] for aa in protein]


def gc_content(nt: str) -> float:
    """GC 含量，输入序列需为纯 ACGT。"""
    nt = "".join(nt.split()).upper()
    if not nt:
        raise SequenceError("核酸序列为空")
    if set(nt) - NT_ALPHABET:
        raise SequenceError("核酸序列包含非法碱基")
    return sum(1 for base in nt if base in "GC") / len(nt)
