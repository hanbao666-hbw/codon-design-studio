"""GC 含量约束（全局与滑窗）。

GC 约束是聚合量，无法压缩进有限自动机状态，因此在求解器中由模拟退火处理。
"""

from __future__ import annotations

from dataclasses import dataclass

from ..sequence import gc_content
from ..usage import gc_windows
from .base import Constraint, Violation


@dataclass(frozen=True)
class GlobalGC(Constraint):
    """整条序列的 GC 含量区间。"""

    low: float = 0.40
    high: float = 0.60
    name: str = "global_gc"

    def __post_init__(self) -> None:
        if not 0.0 <= self.low <= self.high <= 1.0:
            raise ValueError(f"GC 区间非法: [{self.low}, {self.high}]")

    def check(self, nt: str) -> list[Violation]:
        value = gc_content(nt)
        if self.low - 1e-9 <= value <= self.high + 1e-9:
            return []
        return [
            Violation(
                self.name,
                None,
                f"全局 GC={value:.3f} 超出 [{self.low:.2f}, {self.high:.2f}]",
            )
        ]


@dataclass(frozen=True)
class WindowGC(Constraint):
    """逐位滑窗的 GC 含量区间。"""

    window: int = 60
    low: float = 0.30
    high: float = 0.70
    name: str = "window_gc"

    def __post_init__(self) -> None:
        if self.window <= 0:
            raise ValueError("窗口长度必须为正")
        if not 0.0 <= self.low <= self.high <= 1.0:
            raise ValueError(f"GC 区间非法: [{self.low}, {self.high}]")

    def check(self, nt: str) -> list[Violation]:
        violations: list[Violation] = []
        for start, value in enumerate(gc_windows(nt, self.window)):
            if value < self.low - 1e-9:
                violations.append(
                    Violation(
                        self.name,
                        start,
                        f"窗口 [{start},{start + self.window}) GC={value:.3f} 低于 {self.low:.2f}",
                    )
                )
            elif value > self.high + 1e-9:
                violations.append(
                    Violation(
                        self.name,
                        start,
                        f"窗口 [{start},{start + self.window}) GC={value:.3f} 高于 {self.high:.2f}",
                    )
                )
        return violations
