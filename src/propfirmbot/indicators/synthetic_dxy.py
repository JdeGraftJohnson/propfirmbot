"""Synthetic US Dollar Index (DXY) from CME currency futures.

your broker does not list the ICE `DX` contract, so the dollar index
is reconstructed here as the same weighted geometric mean ICE publishes —
built from the CME futures the bot *can* trade.

Official ICE DXY:

    DXY = 50.14348112 · EURUSD^-0.576 · USDJPY^+0.136 · GBPUSD^-0.119
                       · USDCAD^+0.091 · USDSEK^+0.042 · USDCHF^+0.036

Every CME FX future is quoted foreign-currency-in-USD (6E≈1.08, 6J≈0.0068,
6B≈1.27, 6C≈0.73, 6S≈1.12) — the EURUSD convention. Re-expressing the
USD/XXX legs as `1/future` folds every exponent to **−weight**:

    DXY ≈ K · ∏  future_c ^ (−w_c)

So a synthetic DXY is just a weighted geometric mean of the currency
futures with all-negative exponents — it falls when the currencies rise.

SEK has no CME future. With `renormalize=True` (default) the five
tradeable weights are rescaled to sum to 1; the ~4.2% SEK leg is dropped, a
small documented tracking error. The constant `K` cancels in log-returns
and correlations, so it affects only the absolute level — never any
return-based analysis (correlation, beta, divergence z).
"""

from __future__ import annotations

import math
from collections import OrderedDict
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime

    from ..strategy.base import Bar

# ICE-published DXY currency weights.
DXY_WEIGHTS: dict[str, float] = {
    "EUR": 0.576,
    "JPY": 0.136,
    "GBP": 0.119,
    "CAD": 0.091,
    "SEK": 0.042,
    "CHF": 0.036,
}

# ICE DXY normalising constant.
DXY_CONSTANT = 50.14348112

# DXY component → CME front-month contract id (June 2026). SEK omitted: no
# CME contract. Refresh the month suffix on each roll.
CME_DXY_CONTRACTS: dict[str, str] = {
    "EUR": "CON.F.US.EU6.M26",
    "JPY": "CON.F.US.JY6.M26",
    "GBP": "CON.F.US.BP6.M26",
    "CAD": "CON.F.US.CA6.M26",
    "CHF": "CON.F.US.SF6.M26",
}


def effective_weights(present: list[str], *, renormalize: bool = True) -> dict[str, float]:
    """DXY weights for the currencies actually available.

    With `renormalize` the weights are rescaled to sum to 1 over `present`
    (compensating for the missing SEK leg); otherwise the raw ICE weights
    are returned and the geometric mean is slightly under-weighted.
    """
    w = {c: DXY_WEIGHTS[c] for c in present if c in DXY_WEIGHTS}
    if not w:
        raise ValueError("no DXY-component currencies supplied")
    if renormalize:
        total = sum(w.values())
        w = {c: x / total for c, x in w.items()}
    return w


def synthetic_dxy(closes: dict[str, float], *,
                  constant: float = DXY_CONSTANT,
                  renormalize: bool = True) -> float:
    """Synthetic DXY level from a snapshot of currency-future closes.

    `closes` maps currency code (EUR/JPY/GBP/CAD/CHF) → the CME future's
    price (foreign-currency-in-USD convention). Returns the index level.

    Note: correlation / return analysis is invariant to `constant` and to
    `renormalize` — both only rescale the series. They matter only when the
    absolute level is consumed (e.g. plotting against the real DXY).
    """
    weights = effective_weights(list(closes), renormalize=renormalize)
    log_level = math.log(constant)
    for code, w in weights.items():
        px = closes[code]
        if px <= 0:
            raise ValueError(f"non-positive price for {code}: {px}")
        log_level += -w * math.log(px)  # all CME FX futures: foreign-in-USD
    return math.exp(log_level)


def synthetic_dxy_bar(currency_bars: dict[str, "Bar"], *,
                      constant: float = DXY_CONSTANT,
                      renormalize: bool = True) -> "Bar":
    """Build one synthetic-DXY OHLC bar from same-timestamp CME FX-future bars.

    `currency_bars` maps currency code (EUR/JPY/GBP/CAD/CHF) → that currency
    future's Bar for the period. All bars must share a timestamp.

    Synthetic DXY is a strictly *decreasing* function of every currency future
    (all weights enter with a negative exponent), so the index bar maps as:

        open  ← currency opens        close ← currency closes
        high  ← currency LOWS         low   ← currency HIGHS

    The high/low are an upper/lower *bound* on the realised DXY range — they
    assume every leg prints its extreme at the same instant. For 15-minute ORB
    levels this is an accepted, documented approximation.
    """
    from ..strategy.base import Bar  # local import avoids an import cycle

    if not currency_bars:
        raise ValueError("no currency bars supplied")
    ts = next(iter(currency_bars.values())).timestamp
    if any(b.timestamp != ts for b in currency_bars.values()):
        raise ValueError("synthetic_dxy_bar requires same-timestamp bars")

    def level(field: str) -> float:
        return synthetic_dxy({c: getattr(b, field) for c, b in currency_bars.items()},
                             constant=constant, renormalize=renormalize)

    return Bar(
        timestamp=ts,
        open=level("open"),
        high=level("low"),    # currencies at their low  → DXY at its high
        low=level("high"),    # currencies at their high → DXY at its low
        close=level("close"),
        volume=sum(int(b.volume) for b in currency_bars.values()),
    )


class SyntheticDxyAggregator:
    """Folds streaming CME currency-future bars into synthetic-DXY bars.

    Configured with a `{feed_symbol: currency_code}` map (currency codes are
    the EUR/JPY/GBP/CAD/CHF keys of `DXY_WEIGHTS`). `feed(symbol, bar)` buffers
    each leg by timestamp; once every distinct currency has reported the same
    timestamp it returns the assembled synthetic-DXY `Bar` and evicts that
    timestamp. Partial timestamps that never complete are bounded-evicted.

    Used by the ExecutionCoordinator to turn the FX-basket bar streams into the
    reference feed `DxyConfluenceORB.on_reference_bar` consumes.
    """

    def __init__(self, symbol_to_currency: dict[str, str], *,
                 renormalize: bool = True, max_pending: int = 64) -> None:
        if not symbol_to_currency:
            raise ValueError("symbol_to_currency must be non-empty")
        self.symbol_to_currency = dict(symbol_to_currency)
        self.feed_symbols = frozenset(symbol_to_currency)
        self._currencies = frozenset(symbol_to_currency.values())
        self.renormalize = renormalize
        self.max_pending = max_pending
        self._pending: "OrderedDict[datetime, dict[str, Bar]]" = OrderedDict()

    def feed(self, symbol: str, bar: "Bar") -> "Bar | None":
        """Buffer one currency-future bar; return a synthetic-DXY bar when the
        basket for that timestamp is complete, else None."""
        code = self.symbol_to_currency.get(symbol)
        if code is None:
            return None
        legs = self._pending.setdefault(bar.timestamp, {})
        legs[code] = bar
        if self._currencies.issubset(legs):
            self._pending.pop(bar.timestamp, None)
            return synthetic_dxy_bar(legs, renormalize=self.renormalize)
        while len(self._pending) > self.max_pending:
            self._pending.popitem(last=False)
        return None
