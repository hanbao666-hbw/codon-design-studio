"""从 UniProt 抓取基准蛋白集（E. coli K-12，reviewed）。

用法：
    python bench/fetch_proteins.py

结果写入 data/benchmark/proteins.fasta，仓库中已带一份，通常无需重跑。
"""

from __future__ import annotations

import urllib.parse
import urllib.request
from pathlib import Path

QUERY = "organism_id:83333 AND reviewed:true AND length:[120 TO 600]"
FIELDS = "accession,sequence"
SIZE = 50
OUT = Path(__file__).resolve().parents[1] / "data" / "benchmark" / "proteins.fasta"


def fetch() -> list[tuple[str, str]]:
    params = urllib.parse.urlencode(
        {"query": QUERY, "fields": FIELDS, "format": "tsv", "size": SIZE}
    )
    url = f"https://rest.uniprot.org/uniprotkb/search?{params}"
    with urllib.request.urlopen(url, timeout=60) as response:
        text = response.read().decode("utf-8")
    rows = [line for line in text.splitlines() if line.strip()]
    records = []
    for line in rows[1:]:
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        accession, sequence = parts[0], parts[1].strip().upper()
        if set(sequence) <= set("ACDEFGHIKLMNPQRSTVWY"):
            records.append((accession, sequence))
    return records


def main() -> None:
    records = fetch()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as handle:
        for accession, sequence in records:
            handle.write(f">{accession}\n")
            for offset in range(0, len(sequence), 70):
                handle.write(sequence[offset : offset + 70] + "\n")
    print(f"写入 {len(records)} 条序列 -> {OUT}")


if __name__ == "__main__":
    main()
