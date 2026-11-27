"""独立校验器。

刻意不复用求解器的任何检测代码：这里只用逐位扫描与正则，
用于交叉验证优化器输出，并作为实验中给所有工具统一打分的中立裁判。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .constraints.base import Constraint, Violation
from .sequence import gc_content, normalize_nt, normalize_protein, translate
from .tables import Host, load_host
from .usage import cai


@dataclass
class ValidationReport:
    ok: bool
    translation_ok: bool
    protein: str
    translated: str
    cai: float
    gc: float
    length: int
    violations: list[Violation] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "ok": self.ok,
            "translation_ok": self.translation_ok,
            "length": self.length,
            "cai": round(self.cai, 4),
            "gc": round(self.gc, 4),
            "violations": [
                {"rule": v.rule, "position": v.position, "detail": v.detail}
                for v in self.violations
            ],
        }


def validate_design(
    nt: str,
    protein: str,
    host: Host | str,
    constraints: list[Constraint] | None = None,
) -> ValidationReport:
    """校验一条 CDS：翻译一致性 + 全部约束。"""
    host_obj = load_host(host) if isinstance(host, str) else host
    nt_norm = normalize_nt(nt)
    protein_norm = normalize_protein(protein)

    translated = translate(nt_norm)
    body = translated.removesuffix("*")
    translation_ok = body == protein_norm

    violations: list[Violation] = []
    if not translation_ok:
        violations.append(
            Violation(
                "translation",
                None,
                f"翻译结果与目标蛋白不一致（长度 {len(body)} vs {len(protein_norm)}）",
            )
        )
    for constraint in constraints or []:
        violations.extend(constraint.check(nt_norm))

    return ValidationReport(
        ok=not violations,
        translation_ok=translation_ok,
        protein=protein_norm,
        translated=translated,
        cai=cai(nt_norm, host_obj),
        gc=gc_content(nt_norm),
        length=len(nt_norm),
        violations=violations,
    )
