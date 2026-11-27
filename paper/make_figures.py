"""生成论文第 4、6 章所需的全部插图与统计数据。

用法（需禁用用户 site-packages 中损坏的 numpy）：
    python -s paper/make_figures.py
"""

from __future__ import annotations

import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from codonopt import design
from codonopt.constraints import default_constraints
from codonopt.tables import load_host
from codonopt.usage import gc_windows

RESULTS = ROOT / "bench" / "results"
FIGURES = ROOT / "paper" / "figures"
PROTEINS = ROOT / "data" / "benchmark" / "proteins.fasta"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10.5
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False
plt.rcParams["figure.dpi"] = 300
plt.rcParams["savefig.dpi"] = 300

TOOL_LABELS = {
    "unconstrained": "无约束上界",
    "dp_only": "精确 DP",
    "ours": "本文方法",
    "dnachisel": "DNA Chisel",
}
TOOL_COLORS = {
    "unconstrained": "#9CA3AF",
    "dp_only": "#C4B5FD",
    "ours": "#7C3AED",
    "dnachisel": "#0E7490",
}
TOOL_ORDER = ["unconstrained", "dp_only", "ours", "dnachisel"]


def load_fasta(path: Path) -> list[tuple[str, str]]:
    records, name, chunks = [], None, []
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


def load_benchmark() -> list[dict]:
    with (RESULTS / "benchmark.csv").open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def arrow(ax, start, end, color="#4B5563", style="-|>", lw=1.4, ls="-"):
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle=style,
            mutation_scale=14,
            color=color,
            linewidth=lw,
            linestyle=ls,
            shrinkA=2,
            shrinkB=2,
        )
    )


def box(ax, cx, cy, width, height, text, face="#F5F3FF", edge="#7C3AED", size=10.5):
    ax.add_patch(
        FancyBboxPatch(
            (cx - width / 2, cy - height / 2),
            width,
            height,
            boxstyle="round,pad=0.02,rounding_size=0.08",
            linewidth=1.2,
            edgecolor=edge,
            facecolor=face,
        )
    )
    ax.text(cx, cy, text, ha="center", va="center", fontsize=size, color="#1F2030")


def fig_pipeline() -> None:
    fig, ax = plt.subplots(figsize=(7.0, 5.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7.2)
    ax.axis("off")

    stages = [
        (6.55, "输入：蛋白序列 + 目标宿主"),
        (5.65, "反向翻译：构造同义密码子集合"),
        (4.75, "约束分类：局部模式约束 / 全局聚合约束"),
        (3.70, "精确动态规划：自动机状态上的最优求解"),
        (2.60, "模拟退火：GC 约束修复（先可行、再最优）"),
        (1.50, "独立校验器：翻译一致性与全部约束"),
        (0.45, "输出：CDS、CAI/GC 指标、违规报告"),
    ]
    for cy, text in stages:
        box(ax, 4.2, cy, 5.4, 0.62, text)
    for index in range(len(stages) - 1):
        arrow(ax, (4.2, stages[index][0] - 0.32), (4.2, stages[index + 1][0] + 0.32))

    box(ax, 8.40, 3.70, 2.9, 0.9, "酶切位点\n同聚物 / 内部 SD", face="#EEF2FF", edge="#4F46E5", size=9)
    arrow(ax, (8.40, 3.25), (6.95, 3.62), color="#4F46E5", ls="--")
    box(ax, 8.40, 2.60, 2.9, 0.9, "全局 GC\n滑窗 GC", face="#ECFEFF", edge="#0E7490", size=9)
    arrow(ax, (8.40, 2.15), (6.95, 2.52), color="#0E7490", ls="--")

    fig.tight_layout()
    fig.savefig(FIGURES / "fig_4_1_pipeline.png", bbox_inches="tight")
    plt.close(fig)


def fig_architecture() -> None:
    fig, ax = plt.subplots(figsize=(7.4, 3.1))
    ax.set_xlim(0, 12)
    ax.set_ylim(1.75, 6.95)
    ax.axis("off")

    for cx, label in ((2.0, "客户端"), (6.0, "服务层"), (10.0, "算法层")):
        ax.text(cx, 6.62, label, ha="center", va="center", fontsize=9, color="#6B7280")

    box(ax, 2.0, 5.62, 3.1, 0.74, "Vue 3 单页应用\n输入 / 结果 / 曲线 / 历史", size=9)
    box(ax, 2.0, 4.35, 3.1, 0.74, "命令行 codonopt\nhosts / cai / design / validate", size=9)
    box(ax, 6.0, 5.02, 2.9, 1.62, "Flask REST 接口\n/api/design\n/api/validate\n/api/history", size=9)
    box(ax, 6.0, 3.30, 2.9, 0.68, "SQLite 设计历史", face="#ECFEFF", edge="#0E7490", size=9)
    box(
        ax,
        10.0,
        5.02,
        3.3,
        2.10,
        "codonopt 算法内核\n密码子表与 CAI\n自动机 + 精确 DP\n模拟退火（GC）\n独立校验器",
        size=8.6,
    )

    arrow(ax, (3.55, 5.62), (4.55, 5.45))
    arrow(ax, (3.55, 4.45), (4.55, 4.70))
    arrow(ax, (7.45, 5.10), (8.35, 5.10))
    arrow(ax, (6.0, 4.21), (6.0, 3.64), style="<|-|>")

    ax.text(
        6.0,
        2.25,
        "数据来源：Kazusa 密码子使用表、REBASE 酶切位点、UniProt 蛋白序列（随包离线分发）",
        ha="center",
        va="center",
        fontsize=8.6,
        color="#4B5563",
    )
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_3_1_architecture.png", bbox_inches="tight")
    plt.close(fig)


def fig_dp_transition() -> None:
    fig, ax = plt.subplots(figsize=(7.0, 3.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    left = {0: 1.4, 1: 2.6, 2: 3.8}
    right = {0: 1.4, 1: 2.6, 2: 3.8}
    for state, y in left.items():
        ax.add_patch(plt.Circle((2.0, y), 0.34, facecolor="#EDE9FE", edgecolor="#7C3AED", linewidth=1.2))
        ax.text(2.0, y, f"q{state}", ha="center", va="center", fontsize=10)
    for state, y in right.items():
        ax.add_patch(plt.Circle((7.2, y), 0.34, facecolor="#EDE9FE", edgecolor="#7C3AED", linewidth=1.2))
        ax.text(7.2, y, f"q{state}", ha="center", va="center", fontsize=10)

    ax.text(2.0, 4.55, "第 i 位", ha="center", fontsize=10.5, color="#4B5563")
    ax.text(7.2, 4.55, "第 i+1 位", ha="center", fontsize=10.5, color="#4B5563")

    transitions = [(0, 1, "CTG", 0.25, 0.14), (0, 2, "TTA", 0.55, 0.14), (1, 0, "CTC", 0.75, -0.14), (1, 2, "TTG", 0.35, 0.14)]
    for start, end, label, t, offset in transitions:
        arrow(ax, (2.34, left[start]), (6.86, right[end]), color="#7C3AED", lw=1.1)
        px = 2.34 + (6.86 - 2.34) * t
        py = left[start] + (right[end] - left[start]) * t + offset
        ax.text(px, py, label, ha="center", fontsize=9, color="#5B21B6")

    ax.add_patch(plt.Circle((9.1, 1.4), 0.42, facecolor="#FEE2E2", edgecolor="#B91C1C", linewidth=1.2))
    ax.text(9.1, 1.4, "×", ha="center", va="center", fontsize=13, color="#B91C1C")
    arrow(ax, (2.34, 2.6), (8.66, 1.6), color="#B91C1C", lw=1.1, ls="--")
    ax.text(5.1, 1.05, "命中禁用模式，剪枝", fontsize=9, color="#B91C1C")

    ax.text(2.0, 0.55, "状态 dp[i][q]", ha="center", fontsize=9, color="#6B7280")
    ax.text(4.6, 4.95, "读入一个同义密码子（3 个碱基）", ha="center", fontsize=10, color="#374151")
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_4_2_dp.png", bbox_inches="tight")
    plt.close(fig)


def fig_cai_box(rows: list[dict]) -> None:
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    data = [
        [float(row["cai"]) for row in rows if row["tool"] == key] for key in TOOL_ORDER
    ]
    bp = ax.boxplot(
        data,
        tick_labels=[TOOL_LABELS[key] for key in TOOL_ORDER],
        patch_artist=True,
        widths=0.55,
        medianprops={"color": "#1F2030", "linewidth": 1.2},
        whiskerprops={"color": "#6B7280"},
        capprops={"color": "#6B7280"},
        flierprops={"marker": "o", "markersize": 3, "markerfacecolor": "#9CA3AF", "markeredgecolor": "none"},
    )
    for patch, key in zip(bp["boxes"], TOOL_ORDER):
        patch.set_facecolor(TOOL_COLORS[key])
        patch.set_alpha(0.75)
        patch.set_edgecolor("#374151")
    ax.set_ylabel("CAI")
    ax.set_ylim(0.7, 1.02)
    ax.grid(axis="y", linestyle=":", linewidth=0.6, color="#D1D5DB")
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_6_1_cai_box.png", bbox_inches="tight")
    plt.close(fig)


def fig_violations(rows: list[dict]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2))
    labels = [TOOL_LABELS[key] for key in TOOL_ORDER]
    colors = [TOOL_COLORS[key] for key in TOOL_ORDER]

    violations = [
        statistics.mean(float(row["violations"]) for row in rows if row["tool"] == key)
        for key in TOOL_ORDER
    ]
    feasible = [
        100
        * sum(1 for row in rows if row["tool"] == key and row["feasible"] == "True")
        / max(1, sum(1 for row in rows if row["tool"] == key))
        for key in TOOL_ORDER
    ]

    for ax, values, title, ylabel in [
        (axes[0], violations, "（a）平均违规数", "违规数"),
        (axes[1], feasible, "（b）可行率", "可行率 (%)"),
    ]:
        bars = ax.bar(labels, values, color=colors, width=0.6, edgecolor="#374151", linewidth=0.6)
        for bar, value in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                f"{value:.1f}" if ylabel == "违规数" else f"{value:.0f}%",
                ha="center",
                va="bottom",
                fontsize=9,
            )
        ax.set_title(title, fontsize=10.5)
        ax.set_ylabel(ylabel)
        ax.grid(axis="y", linestyle=":", linewidth=0.6, color="#D1D5DB")
        ax.set_axisbelow(True)
        ax.tick_params(axis="x", labelsize=9)

    axes[1].set_ylim(0, 115)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_6_2_violations.png", bbox_inches="tight")
    plt.close(fig)


def fig_runtime(rows: list[dict]) -> None:
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    times = [
        statistics.mean(float(row["runtime_ms"]) for row in rows if row["tool"] == key)
        for key in TOOL_ORDER
    ]
    bars = ax.bar(
        [TOOL_LABELS[key] for key in TOOL_ORDER],
        times,
        color=[TOOL_COLORS[key] for key in TOOL_ORDER],
        width=0.58,
        edgecolor="#374151",
        linewidth=0.6,
    )
    ax.set_yscale("log")
    ax.set_ylabel("单条序列耗时 (ms, 对数坐标)")
    for bar, value in zip(bars, times):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            max(value, 0.6) * 1.15,
            f"{value:.0f}",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    ax.grid(axis="y", linestyle=":", linewidth=0.6, color="#D1D5DB")
    ax.set_axisbelow(True)
    ax.set_ylim(0.5, max(times) * 3)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_6_3_runtime.png", bbox_inches="tight")
    plt.close(fig)


def fig_case(accession: str, protein: str, host, constraints) -> dict:
    result = design(protein, host=host, constraints=constraints, seed=0)
    unconstrained = "".join(host.preferred(aa) for aa in protein) + "TAA"

    ours_windows = gc_windows(result.nt, 60)
    base_windows = gc_windows(unconstrained, 60)

    fig, ax = plt.subplots(figsize=(7.0, 3.3))
    ax.axhspan(0.30, 0.70, color="#EDE9FE", alpha=0.6, label="约束区间")
    ax.plot(base_windows, color="#9CA3AF", linewidth=1.2, label="无约束上界")
    ax.plot(ours_windows, color="#7C3AED", linewidth=1.4, label="本文方法")
    ax.axhline(0.30, color="#F59E0B", linestyle="--", linewidth=0.9)
    ax.axhline(0.70, color="#F59E0B", linestyle="--", linewidth=0.9)
    ax.set_xlabel("窗口起始位置 (nt)")
    ax.set_ylabel("窗口 GC 含量")
    ax.set_ylim(0.1, 0.95)
    ax.grid(linestyle=":", linewidth=0.6, color="#D1D5DB")
    ax.legend(frameon=False, fontsize=9, loc="lower right", ncol=2)
    ax.set_title(f"案例 {accession}（{len(protein)} aa）", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_6_4_gc_window.png", bbox_inches="tight")
    plt.close(fig)

    weights = host.weights
    limit = 120
    fig, ax = plt.subplots(figsize=(7.0, 3.0))
    positions = range(min(limit, len(protein)))
    ax.plot(
        list(positions),
        [weights[c] for c in [unconstrained[i * 3 : i * 3 + 3] for i in positions]],
        color="#9CA3AF",
        linewidth=1.0,
        marker="o",
        markersize=2.2,
        label="无约束上界",
    )
    ax.plot(
        list(positions),
        [weights[c] for c in [result.nt[i * 3 : i * 3 + 3] for i in positions]],
        color="#7C3AED",
        linewidth=1.0,
        marker="o",
        markersize=2.2,
        label="本文方法",
    )
    ax.set_xlabel("密码子序号")
    ax.set_ylabel("相对适应度 w")
    ax.set_ylim(0, 1.08)
    ax.grid(linestyle=":", linewidth=0.6, color="#D1D5DB")
    ax.legend(frameon=False, fontsize=9, loc="lower right", ncol=2)
    ax.set_title(f"案例 {accession}：逐密码子适应度（前 {len(positions)} 个）", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_6_5_codon_weight.png", bbox_inches="tight")
    plt.close(fig)

    outside = sum(1 for value in base_windows if value < 0.30 - 1e-9 or value > 0.70 + 1e-9)
    return {
        "accession": accession,
        "length_aa": len(protein),
        "nt_length": len(result.nt),
        "cai_ours": result.cai,
        "cai_unconstrained": 1.0,
        "gc_ours": result.gc,
        "gc_unconstrained": sum(1 for ch in unconstrained if ch in "GC") / len(unconstrained),
        "windows_total": len(base_windows),
        "windows_outside_unconstrained": outside,
    }


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    rows = load_benchmark()
    proteins = load_fasta(PROTEINS)
    host = load_host("ecoli_k12")
    constraints = default_constraints()

    fig_architecture()
    fig_pipeline()
    fig_dp_transition()
    fig_cai_box(rows)
    fig_violations(rows)
    fig_runtime(rows)

    accession, protein = proteins[0]
    case = fig_case(accession, protein, host, constraints)

    stats = {
        "n_proteins": len(proteins),
        "mean_length": round(statistics.mean(len(p) for _, p in proteins), 1),
        "min_length": min(len(p) for _, p in proteins),
        "max_length": max(len(p) for _, p in proteins),
        "case": case,
        "tools": {},
    }
    for key in TOOL_ORDER:
        subset = [row for row in rows if row["tool"] == key]
        cai_values = [float(row["cai"]) for row in subset]
        stats["tools"][key] = {
            "label": TOOL_LABELS[key],
            "cai_mean": round(statistics.mean(cai_values), 4),
            "cai_sd": round(statistics.stdev(cai_values), 4),
            "cai_min": round(min(cai_values), 4),
            "cai_max": round(max(cai_values), 4),
            "gc_mean": round(statistics.mean(float(row["gc"]) for row in subset), 4),
            "violations_mean": round(
                statistics.mean(float(row["violations"]) for row in subset), 2
            ),
            "hits_mean": round(statistics.mean(float(row["enzyme_hits"]) for row in subset), 2),
            "feasible_rate": round(
                sum(1 for row in subset if row["feasible"] == "True") / len(subset), 4
            ),
            "runtime_mean": round(statistics.mean(float(row["runtime_ms"]) for row in subset), 1),
        }

    (ROOT / "paper" / "stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
