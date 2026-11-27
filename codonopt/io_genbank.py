"""最小可用的 GenBank 写出器。"""

from __future__ import annotations

from datetime import date


def _origin_block(nt: str) -> str:
    lines = []
    for offset in range(0, len(nt), 60):
        chunk = nt[offset : offset + 60]
        groups = " ".join(chunk[i : i + 10] for i in range(0, len(chunk), 10))
        lines.append(f"{offset + 1:>9} {groups}")
    return "\n".join(lines)


def to_genbank(
    nt: str,
    protein: str,
    host_label: str,
    name: str = "synthetic_cds",
) -> str:
    """生成可直接导入 SnapGene/Benchling 的 GenBank 文本。"""
    nt = nt.upper()
    today = date.today().strftime("%d-%b-%Y").upper()
    header = (
        f"LOCUS       {name:<16}{len(nt):>11} bp    DNA     linear   SYN {today}\n"
        f"DEFINITION  Codon-optimized CDS for {host_label}.\n"
        "ACCESSION   .\n"
        "VERSION     .\n"
        "KEYWORDS    .\n"
        "SOURCE      synthetic construct\n"
        "  ORGANISM  synthetic construct\n"
        "            other sequences; artificial sequences.\n"
        "FEATURES             Location/Qualifiers\n"
        f"     source          1..{len(nt)}\n"
        '                     /organism="synthetic construct"\n'
        '                     /mol_type="other DNA"\n'
        f"     CDS             1..{len(nt)}\n"
        f'                     /translation="{protein}"\n'
        "ORIGIN\n"
    )
    return header + _origin_block(nt) + "\n//\n"


def to_fasta(nt: str, name: str = "synthetic_cds", width: int = 70) -> str:
    """生成 FASTA 文本。"""
    nt = nt.upper()
    lines = [f">{name}"]
    for offset in range(0, len(nt), width):
        lines.append(nt[offset : offset + width])
    return "\n".join(lines) + "\n"
