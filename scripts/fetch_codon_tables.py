"""从 Kazusa 密码子使用数据库重新生成宿主频率表。

用法：
    python scripts/fetch_codon_tables.py

生成的 CSV 位于 codonopt/data/codon_usage/，随包分发。
"""

from __future__ import annotations

import csv
from pathlib import Path

import python_codon_tables as pct

# Kazusa 物种编号（Taxonomy ID）
HOSTS = {
    "ecoli_k12": "83333",
    "ecoli_b": "316407",
    "s_cerevisiae": "4932",
    "h_sapiens": "9606",
}

OUT_DIR = Path(__file__).resolve().parents[1] / "codonopt" / "data" / "codon_usage"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for key, taxid in HOSTS.items():
        table = pct.get_codons_table(taxid, replace_U_by_T=True, web_timeout=30)
        rows = [
            (codon, f"{freq:.6f}")
            for _aa, codons in table.items()
            for codon, freq in sorted(codons.items())
        ]
        target = OUT_DIR / f"{key}.csv"
        with target.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["codon", "frequency"])
            writer.writerows(rows)
        print(f"{key}: {len(rows)} 个密码子 -> {target}")


if __name__ == "__main__":
    main()
