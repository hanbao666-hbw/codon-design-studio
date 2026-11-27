"""Codon Design Studio - 约束感知的密码子优化。

算法内核与 Web 层解耦，可独立作为库或命令行工具使用。
"""

from .constraints import (
    Constraint,
    ForbiddenPatterns,
    GlobalGC,
    Homopolymer,
    Violation,
    WindowGC,
    default_constraints,
    internal_sd_sites,
    restriction_sites,
)
from .sequence import SequenceError, gc_content, normalize_nt, normalize_protein, translate
from .solvers import DesignResult, InfeasibleError, design
from .tables import Host, available_hosts, load_host
from .usage import cai, codon_counts, rscu
from .validate import ValidationReport, validate_design

__version__ = "0.1.0"

__all__ = [
    "Constraint",
    "DesignResult",
    "ForbiddenPatterns",
    "GlobalGC",
    "Homopolymer",
    "Host",
    "InfeasibleError",
    "SequenceError",
    "ValidationReport",
    "Violation",
    "WindowGC",
    "__version__",
    "available_hosts",
    "cai",
    "codon_counts",
    "default_constraints",
    "design",
    "gc_content",
    "internal_sd_sites",
    "load_host",
    "normalize_nt",
    "normalize_protein",
    "restriction_sites",
    "rscu",
    "translate",
    "validate_design",
]
