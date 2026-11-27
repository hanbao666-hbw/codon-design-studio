"""约束集合与常用预设。"""

from __future__ import annotations

from .base import Constraint, Violation
from .gc import GlobalGC, WindowGC
from .patterns import (
    RESTRICTION_SITES,
    ForbiddenPatterns,
    Homopolymer,
    internal_sd_sites,
    restriction_sites,
)

__all__ = [
    "RESTRICTION_SITES",
    "Constraint",
    "ForbiddenPatterns",
    "GlobalGC",
    "Homopolymer",
    "Violation",
    "WindowGC",
    "default_constraints",
    "internal_sd_sites",
    "restriction_sites",
]


def default_constraints(
    gc: tuple[float, float] = (0.40, 0.60),
    window: int = 60,
    window_gc: tuple[float, float] | None = (0.30, 0.70),
    max_homopolymer: int = 5,
    avoid_restriction: bool = True,
    avoid_internal_sd: bool = False,
    enzymes: list[str] | None = None,
) -> list[Constraint]:
    """构建一套默认工程约束。

    默认包含：全局 GC、滑窗 GC、同聚物、常用酶切位点；
    内部 SD 序列默认关闭（对短序列过于严格，按需开启）。
    """
    constraints: list[Constraint] = [GlobalGC(*gc)]
    if window_gc is not None:
        constraints.append(WindowGC(window=window, low=window_gc[0], high=window_gc[1]))
    constraints.append(Homopolymer(max_homopolymer))
    if avoid_restriction:
        constraints.append(restriction_sites(enzymes))
    if avoid_internal_sd:
        constraints.append(internal_sd_sites())
    return constraints
