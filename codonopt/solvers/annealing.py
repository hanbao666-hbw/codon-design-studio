"""启发式修复：模拟退火处理 GC 等聚合约束。

DP 已经保证模式约束与翻译正确性；退火只在同义替换的邻域内搜索，
以最小的 CAI 代价把全局 GC 与滑窗 GC 拉回可行域。
"""

from __future__ import annotations

import random
from math import exp, log

from ..constraints import Constraint, GlobalGC, WindowGC
from ..tables import GENETIC_CODE, Host

_GC_PENALTY = 5.0
_WINDOW_PENALTY = 3.0
_VIOLATION_SURCHARGE = 5.0


class _State:
    """可增量更新的序列状态。"""

    def __init__(
        self,
        codons: list[str],
        host: Host,
        constraints: list[Constraint],
        movable: int | None = None,
    ) -> None:
        self.codons = list(codons)
        self.nt = list("".join(codons))
        self.length = len(self.nt)
        self.movable = len(self.codons) if movable is None else min(movable, len(self.codons))
        self.weights = host.weights
        self.logw_total = sum(self._logw(c) for c in self.codons)

        self.gc: GlobalGC | None = next(
            (c for c in constraints if isinstance(c, GlobalGC)), None
        )
        self.window: WindowGC | None = next(
            (c for c in constraints if isinstance(c, WindowGC)), None
        )
        self.patterns = tuple(p for c in constraints for p in c.patterns())
        self.max_pattern_len = max((len(p) for p in self.patterns), default=0)

        self.gc_total = sum(1 for base in self.nt if base in "GC")
        self.win_counts: list[int] = []
        self.bad_set: set[int] = set()
        self.win_bad = 0
        if self.window is not None:
            self._init_windows()

    # ---------- 初始化 ----------
    def _init_windows(self) -> None:
        window = self.window.window
        flags = [1 if base in "GC" else 0 for base in self.nt]
        current = sum(flags[:window])
        counts = [current]
        for end in range(window, len(flags)):
            current += flags[end] - flags[end - window]
            counts.append(current)
        self.win_counts = counts
        self.bad_set = {i for i, value in enumerate(counts) if self._bad(value)}
        self.win_bad = len(self.bad_set)

    def _bad(self, count: int) -> bool:
        window = self.window
        return count < window.low * window.window - 1e-9 or count > window.high * window.window + 1e-9

    # ---------- 目标函数 ----------
    @property
    def has_aggregate(self) -> bool:
        return self.gc is not None or self.window is not None

    def gc_violated(self) -> bool:
        if self.gc is None:
            return False
        return (
            self.gc_total < self.gc.low * self.length - 1e-9
            or self.gc_total > self.gc.high * self.length + 1e-9
        )

    def energy(self) -> float:
        value = -self.logw_total
        if self.gc is not None:
            low = self.gc.low * self.length
            high = self.gc.high * self.length
            excess = max(0.0, low - self.gc_total, self.gc_total - high)
            if excess > 0:
                # 只要越界就附加固定惩罚，避免为微小越界牺牲可行性
                value += _GC_PENALTY * excess + _VIOLATION_SURCHARGE
        value += _WINDOW_PENALTY * self.win_bad
        return value

    # ---------- 邻域与可行性 ----------
    def locally_feasible(self, position: int, codon: str) -> bool:
        """替换后局部窗口内不出现任何禁用模式。"""
        if not self.patterns:
            return True
        start = 3 * position
        low = max(0, start - self.max_pattern_len + 1)
        high = min(self.length, start + 3 + self.max_pattern_len - 1)
        window = "".join(self.nt[low:start]) + codon + "".join(self.nt[start + 3 : high])
        return not any(pattern in window for pattern in self.patterns)

    def apply(self, position: int, codon: str) -> None:
        """把第 position 个密码子替换为 codon，增量更新全部统计量。"""
        start = 3 * position
        old_codon = self.codons[position]
        if old_codon == codon:
            return
        self.codons[position] = codon
        for offset in range(3):
            new_base = codon[offset]
            old_base = self.nt[start + offset]
            if new_base == old_base:
                continue
            delta = (1 if new_base in "GC" else 0) - (1 if old_base in "GC" else 0)
            self.nt[start + offset] = new_base
            if delta:
                self.gc_total += delta
                if self.window is not None:
                    self._apply_windows(start + offset, delta)
        self.logw_total += self._logw(codon) - self._logw(old_codon)

    def _logw(self, codon: str) -> float:
        """终止密码子的相对适应度为 0，不参与 CAI，按 0 处理。"""
        weight = self.weights[codon]
        return log(weight) if weight > 0 else 0.0

    def _apply_windows(self, nt_position: int, delta: int) -> None:
        window = self.window.window
        low = max(0, nt_position - window + 1)
        high = min(self.length - window, nt_position)
        for start in range(low, high + 1):
            before = self._bad(self.win_counts[start])
            self.win_counts[start] += delta
            after = self._bad(self.win_counts[start])
            if before != after:
                self.win_bad += 1 if after else -1
                if after:
                    self.bad_set.add(start)
                else:
                    self.bad_set.discard(start)

    def pick_position(self, rng: random.Random) -> int:
        """70% 概率落在违规窗口内，加快收敛；终止密码子等不可动位置会被排除。"""
        if self.movable <= 0:
            return 0
        if self.bad_set and rng.random() < 0.7:
            start = rng.choice(tuple(self.bad_set))
            window = self.window.window
            low = min(start // 3, self.movable - 1)
            high = min(self.movable - 1, (start + window) // 3 + 1)
            return rng.randint(low, high)
        return rng.randrange(self.movable)


def repair(
    codons: list[str],
    host: Host,
    constraints: list[Constraint],
    seed: int = 0,
    iterations: int = 4000,
    temperature: float = 2.0,
    cooling: float = 0.9996,
    movable: int | None = None,
) -> tuple[list[str], dict]:
    """在同义替换邻域上做模拟退火，返回修复后的密码子序列与统计信息。

    ``movable`` 限定前多少个密码子可被替换，用于固定末尾终止密码子。
    """
    state = _State(codons, host, constraints, movable=movable)
    if not state.has_aggregate or (state.win_bad == 0 and not state.gc_violated()):
        return list(codons), {"iterations": 0, "accepted": 0, "energy": state.energy()}

    rng = random.Random(seed)
    best = list(state.codons)
    best_energy = state.energy()
    accepted = 0
    used = 0
    temp = temperature

    for step in range(iterations):
        used = step + 1
        position = state.pick_position(rng)
        current = state.codons[position]
        amino_acid = GENETIC_CODE[current]
        options = [c for c in host.codons_for(amino_acid) if c != current]
        if not options:
            temp *= cooling
            continue
        candidate = rng.choice(options)
        if not state.locally_feasible(position, candidate):
            temp *= cooling
            continue

        before = state.energy()
        state.apply(position, candidate)
        after = state.energy()
        if after <= before or rng.random() < exp((before - after) / temp):
            accepted += 1
            if after < best_energy - 1e-12:
                best_energy = after
                best = list(state.codons)
        else:
            state.apply(position, current)
        temp *= cooling

        if temp < 1e-3 and state.win_bad == 0 and not state.gc_violated():
            break

    # 第二阶段：若已可行，在可行域内做 CAI 爬山，回收退火过程中损失的适应度
    best_state = _State(best, host, constraints, movable=movable)
    polished = 0
    if best_state.movable > 0 and best_state.win_bad == 0 and not best_state.gc_violated():
        best, polished = _polish_cai(best_state, host, rng, budget=max(1500, iterations // 2))

    return best, {
        "iterations": used,
        "accepted": accepted,
        "polished": polished,
        "energy": best_energy,
    }


def _polish_cai(state: _State, host: Host, rng: random.Random, budget: int) -> tuple[list[str], int]:
    """可行解上的爬山：只接受"仍可行且适应度更高"的同义替换。"""
    improved = 0
    for _ in range(budget):
        position = rng.randrange(state.movable)
        current = state.codons[position]
        options = [c for c in host.codons_for(GENETIC_CODE[current]) if c != current]
        if not options:
            continue
        candidate = rng.choice(options)
        if not state.locally_feasible(position, candidate):
            continue
        before = state.logw_total
        state.apply(position, candidate)
        feasible = state.win_bad == 0 and not state.gc_violated()
        if feasible and state.logw_total > before + 1e-12:
            improved += 1
        else:
            state.apply(position, current)
    return list(state.codons), improved
