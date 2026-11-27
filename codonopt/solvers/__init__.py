"""求解器集合。"""

from .design import DesignResult, InfeasibleError, design
from .dp import solve, unconstrained_upper_bound

__all__ = ["DesignResult", "InfeasibleError", "design", "solve", "unconstrained_upper_bound"]
