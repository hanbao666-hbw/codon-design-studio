"""求解器：精确 DP、模拟退火修复、以及组合二者的完整设计流程。"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..automaton import AhoCorasick
from ..constraints import Constraint, Violation, default_constraints
from ..sequence import normalize_protein
from ..tables import Host, load_host
from ..validate import ValidationReport, validate_design
from .annealing import repair
from .dp import solve, unconstrained_upper_bound

__all__ = [
    "DesignResult",
    "InfeasibleError",
    "default_constraints",
    "design",
    "unconstrained_upper_bound",
]


class InfeasibleError(RuntimeError):
    """在给定模式约束下不存在可行序列。"""


@dataclass
class DesignResult:
    nt: str
    protein: str
    host: str
    cai: float
    gc: float
    feasible: bool
    violations: list[Violation] = field(default_factory=list)
    score: float = 0.0
    iterations: int = 0
    report: ValidationReport | None = None

    def as_dict(self) -> dict:
        return {
            "host": self.host,
            "protein_length": len(self.protein),
            "nt_length": len(self.nt),
            "cai": round(self.cai, 4),
            "gc": round(self.gc, 4),
            "feasible": self.feasible,
            "score": round(self.score, 4),
            "iterations": self.iterations,
            "violations": [
                {"rule": v.rule, "position": v.position, "detail": v.detail}
                for v in self.violations
            ],
            "nt": self.nt,
        }


def design(
    protein: str,
    host: str | Host = "ecoli_k12",
    constraints: list[Constraint] | None = None,
    seed: int = 0,
    iterations: int = 4000,
    add_stop: bool = True,
) -> DesignResult:
    """在约束下设计一条 CDS。

    1. Aho-Corasick 自动机状态 DP：精确满足全部局部模式约束，最大化对数适应度
    2. 若存在 GC 类聚合约束，用模拟退火做最小代价修复
    3. 独立校验器复核
    """
    host_obj = load_host(host) if isinstance(host, str) else host
    protein_norm = normalize_protein(protein)
    if constraints is None:
        constraints = default_constraints()
    constraints = list(constraints)

    patterns = tuple(p for constraint in constraints for p in constraint.patterns())
    automaton = AhoCorasick(patterns)

    # 终止密码子一并纳入 DP，避免它与末位密码子拼出酶切位点
    target = protein_norm + ("*" if add_stop else "")
    codons = solve(target, host_obj, automaton)
    if codons is None:
        raise InfeasibleError(
            "在给定模式约束下不存在可行序列，请放宽禁用模式（如减少酶切位点或同聚物上限）"
        )

    movable = len(protein_norm)
    attempts = ((seed, iterations), (seed + 1, iterations * 2))
    best_result: DesignResult | None = None
    for attempt_seed, attempt_iterations in attempts:
        repaired, stats = repair(
            codons,
            host_obj,
            constraints,
            seed=attempt_seed,
            iterations=attempt_iterations,
            movable=movable,
        )
        nt = "".join(repaired)
        report = validate_design(nt, protein_norm, host_obj, constraints)
        result = DesignResult(
            nt=nt,
            protein=protein_norm,
            host=host_obj.key,
            cai=report.cai,
            gc=report.gc,
            feasible=report.ok,
            violations=list(report.violations),
            score=stats["energy"],
            iterations=stats["iterations"],
            report=report,
        )
        if best_result is None or _rank(result) < _rank(best_result):
            best_result = result
        if report.ok:
            break

    assert best_result is not None
    return best_result


def _rank(result: DesignResult) -> tuple[int, float]:
    """先比违规数量，再比 CAI（越大越好）。"""
    return (len(result.violations), -result.cai)
