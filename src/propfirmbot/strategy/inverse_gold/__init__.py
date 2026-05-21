"""Inverse-Gold Divergence — a separate, cross-asset mean-reversion strategy.

Kept in its own package because, unlike the single-asset MGC scalp
strategies, it consumes two contracts (a currency future + gold) and carries
its own research artefacts. See `divergence.py` and `SPEC.md`.
"""

from .divergence import InverseGoldDivergence

__all__ = ["InverseGoldDivergence"]
