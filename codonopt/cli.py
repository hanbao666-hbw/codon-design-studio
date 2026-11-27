"""命令行入口：``codonopt``。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .constraints import (
    Constraint,
    GlobalGC,
    Homopolymer,
    WindowGC,
    restriction_sites,
)
from .io_genbank import to_fasta, to_genbank
from .sequence import SequenceError
from .solvers import InfeasibleError, design
from .tables import available_hosts, load_host
from .usage import cai
from .validate import validate_design


def _add_constraint_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--host", default="ecoli_k12", help="宿主名称，见 `codonopt hosts`")
    parser.add_argument("--gc-min", type=float, default=0.40, help="全局 GC 下限")
    parser.add_argument("--gc-max", type=float, default=0.60, help="全局 GC 上限")
    parser.add_argument("--no-gc", action="store_true", help="不约束全局 GC")
    parser.add_argument("--window", type=int, default=60, help="滑窗长度")
    parser.add_argument("--window-min", type=float, default=0.30, help="滑窗 GC 下限")
    parser.add_argument("--window-max", type=float, default=0.70, help="滑窗 GC 上限")
    parser.add_argument("--no-window", action="store_true", help="不约束滑窗 GC")
    parser.add_argument("--max-run", type=int, default=5, help="同聚物最大长度")
    parser.add_argument("--no-restriction", action="store_true", help="不规避酶切位点")


def _build_constraints(args: argparse.Namespace) -> list[Constraint]:
    constraints: list[Constraint] = []
    if not args.no_gc:
        constraints.append(GlobalGC(args.gc_min, args.gc_max))
    if not args.no_window:
        constraints.append(
            WindowGC(window=args.window, low=args.window_min, high=args.window_max)
        )
    constraints.append(Homopolymer(args.max_run))
    if not args.no_restriction:
        constraints.append(restriction_sites())
    return constraints


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="codonopt",
        description="Codon Design Studio - 约束感知的密码子优化",
    )
    parser.add_argument("--version", action="version", version=f"codonopt {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("hosts", help="列出支持的宿主")

    cai_parser = sub.add_parser("cai", help="计算 CAI")
    cai_parser.add_argument("--host", default="ecoli_k12")
    cai_parser.add_argument("--seq", required=True, help="核酸序列")

    validate_parser = sub.add_parser("validate", help="校验序列是否满足约束")
    _add_constraint_args(validate_parser)
    validate_parser.add_argument("--nt", required=True, help="核酸序列")
    validate_parser.add_argument("--protein", required=True, help="目标蛋白序列")

    design_parser = sub.add_parser("design", help="在约束下设计 CDS")
    _add_constraint_args(design_parser)
    design_parser.add_argument("--protein", required=True, help="目标蛋白序列")
    design_parser.add_argument("--seed", type=int, default=0)
    design_parser.add_argument("--iterations", type=int, default=4000)
    design_parser.add_argument("--no-stop", action="store_true", help="不追加终止密码子")
    design_parser.add_argument("--format", choices=["json", "fasta", "genbank"], default="json")
    design_parser.add_argument("--out", help="输出文件路径")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "hosts":
            for host in available_hosts():
                print(f"{host.key:<14} {host.label}")
            return 0

        if args.command == "cai":
            host = load_host(args.host)
            print(f"{cai(args.seq, host):.4f}")
            return 0

        if args.command == "validate":
            host = load_host(args.host)
            report = validate_design(args.nt, args.protein, host, _build_constraints(args))
            print(json.dumps(report.as_dict(), ensure_ascii=False, indent=2))
            return 0 if report.ok else 1

        if args.command == "design":
            result = design(
                protein=args.protein,
                host=args.host,
                constraints=_build_constraints(args),
                seed=args.seed,
                iterations=args.iterations,
                add_stop=not args.no_stop,
            )
            if args.format == "fasta":
                text = to_fasta(result.nt)
            elif args.format == "genbank":
                host = load_host(args.host)
                text = to_genbank(result.nt, result.protein, host.label)
            else:
                text = json.dumps(result.as_dict(), ensure_ascii=False, indent=2)

            if args.out:
                Path(args.out).write_text(text, encoding="utf-8")
                summary = {k: v for k, v in result.as_dict().items() if k != "nt"}
                print(json.dumps(summary, ensure_ascii=False, indent=2))
            else:
                print(text)
            return 0 if result.feasible else 2

    except (SequenceError, ValueError, FileNotFoundError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1
    except InfeasibleError as exc:
        print(f"不可行: {exc}", file=sys.stderr)
        return 3

    parser.error("未知命令")
    return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
