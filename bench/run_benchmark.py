"""对比实验：本工具（DP 精确解 / DP+退火）vs DNA Chisel vs 无约束上界。

用法：
    python -s bench/run_benchmark.py --limit 5     # 快速验证
    python -s bench/run_benchmark.py               # 全量 50 条

注意：DNA Chisel 依赖 numpy，若用户目录存在损坏的 numpy，请使用 ``python -s``
禁用用户 site-packages，否则会报 DLL 加载失败。
"""

from __future__ import annotations

import argparse
import csv
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from codonopt.automaton import AhoCorasick
from codonopt.constraints import default_constraints, restriction_sites
from codonopt.solvers import design
from codonopt.solvers.dp import solve
from codonopt.tables import load_host
from codonopt.validate import validate_design

PROTEINS = ROOT / "data" / "benchmark" / "proteins.fasta"
RESULTS = ROOT / "bench" / "results"

STOP = "TAA"


def load_fasta(path: Path) -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    name, chunks = None, []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(">"):
            if name:
                records.append((name, "".join(chunks)))
            name, chunks = line[1:].strip(), []
        elif line.strip():
            chunks.append(line.strip())
    if name:
        records.append((name, "".join(chunks)))
    return records


def score(nt: str, protein: str, host, constraints) -> dict:
    """用独立校验器给任意工具的产物打分，保证同一把尺子。"""
    report = validate_design(nt, protein, host, constraints)
    return {
        "cai": report.cai,
        "gc": report.gc,
        "violations": len(report.violations),
        "enzyme_hits": len(restriction_sites().check(nt)),
        "feasible": report.ok,
    }


def run_unconstrained(protein: str, host) -> str:
    return "".join(host.preferred(amino_acid) for amino_acid in protein) + STOP


def run_dp_only(protein: str, host, constraints) -> str:
    patterns = tuple(p for c in constraints for p in c.patterns())
    codons = solve(protein, host, AhoCorasick(patterns))
    if codons is None:
        raise RuntimeError("DP 无解")
    return "".join(codons) + STOP


def run_ours(protein: str, host, constraints, seed: int) -> str:
    return design(protein, host=host, constraints=constraints, seed=seed).nt


def run_dnachisel(protein: str, host, constraints) -> str:
    from dnachisel import (
        AvoidPattern,
        CodonOptimize,
        DnaOptimizationProblem,
        EnforceGCContent,
        EnforceTranslation,
    )

    seed_sequence = "".join(host.preferred(aa) for aa in protein) + STOP
    problem = DnaOptimizationProblem(
        sequence=seed_sequence,
        constraints=[
            EnforceTranslation(translation=protein + "*"),
            EnforceGCContent(mini=0.40, maxi=0.60),
            EnforceGCContent(mini=0.30, maxi=0.70, window=60),
            *[AvoidPattern(f"{enzyme}_site") for enzyme in restriction_sites().labels().values()],
            *[AvoidPattern(base * 5) for base in "ACGT"],
        ],
        objectives=[CodonOptimize(species="e_coli")],
        logger=None,
    )
    problem.resolve_constraints()
    problem.optimize()
    return str(problem.sequence)


TOOLS = {
    "unconstrained": ("无约束上界", lambda p, h, c, s: run_unconstrained(p, h)),
    "dp_only": ("精确 DP（仅模式约束）", lambda p, h, c, s: run_dp_only(p, h, c)),
    "ours": ("本工具 DP+退火", run_ours),
    "dnachisel": ("DNA Chisel", lambda p, h, c, s: run_dnachisel(p, h, c)),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0, help="只跑前 N 条，0 表示全部")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--skip", nargs="*", default=[], help="跳过的方法 key")
    args = parser.parse_args()

    host = load_host("ecoli_k12")
    constraints = default_constraints()
    proteins = load_fasta(PROTEINS)
    if args.limit:
        proteins = proteins[: args.limit]

    rows: list[dict] = []
    for index, (accession, protein) in enumerate(proteins):
        for key, (label, runner) in TOOLS.items():
            if key in args.skip:
                continue
            started = time.perf_counter()
            try:
                nt = runner(protein, host, constraints, args.seed + index)
                status = "ok"
            except Exception as exc:  # noqa: BLE001 - 记录失败而不是中断整批
                nt, status = "", f"error: {type(exc).__name__}"
            elapsed = (time.perf_counter() - started) * 1000
            if nt:
                metrics = score(nt, protein, host, constraints)
            else:
                metrics = {"cai": 0.0, "gc": 0.0, "violations": -1, "enzyme_hits": -1, "feasible": False}
            rows.append(
                {
                    "protein": accession,
                    "length_aa": len(protein),
                    "tool": key,
                    "tool_label": label,
                    "status": status,
                    "cai": round(metrics["cai"], 4),
                    "gc": round(metrics["gc"], 4),
                    "violations": metrics["violations"],
                    "enzyme_hits": metrics["enzyme_hits"],
                    "feasible": metrics["feasible"],
                    "runtime_ms": round(elapsed, 1),
                }
            )
        print(f"[{index + 1}/{len(proteins)}] {accession} ({len(protein)} aa)")

    RESULTS.mkdir(parents=True, exist_ok=True)
    csv_path = RESULTS / "benchmark.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    summary = build_summary(rows)
    (RESULTS / "summary.md").write_text(summary, encoding="utf-8")
    print(summary)


def build_summary(rows: list[dict]) -> str:
    lines = ["| 方法 | CAI | GC | 违规数(均值) | 酶切位点(均值) | 可行率 | 耗时(ms) |", "|---|---|---|---|---|---|---|"]
    for key, (label, _) in TOOLS.items():
        subset = [r for r in rows if r["tool"] == key and r["status"] == "ok"]
        if not subset:
            continue
        cai = [r["cai"] for r in subset]
        gc = [r["gc"] for r in subset]
        violations = [r["violations"] for r in subset]
        hits = [r["enzyme_hits"] for r in subset]
        feasible = sum(1 for r in subset if r["feasible"]) / len(subset)
        runtime = statistics.mean(r["runtime_ms"] for r in subset)
        lines.append(
            f"| {label} | {statistics.mean(cai):.3f} ± {statistics.stdev(cai) if len(cai) > 1 else 0:.3f} "
            f"| {statistics.mean(gc) * 100:.1f}% | {statistics.mean(violations):.1f} "
            f"| {statistics.mean(hits):.1f} | {feasible * 100:.0f}% | {runtime:.0f} |"
        )
    total = len({r["protein"] for r in rows})
    return f"样本：{total} 条 E. coli K-12 蛋白（120–600 aa，UniProt reviewed）\n\n" + "\n".join(lines)


if __name__ == "__main__":
    main()
