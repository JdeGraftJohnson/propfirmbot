"""Pre-trade veto enforcing the prop firm account rules.

your prop firm enforces these rules server-side: by the time their server flattens a
breach, the account is already blown. So the bot self-enforces *before*
sending an order. Any rule change ships first to docs/runbooks/prop_firm_rules.md
and only then to PropFirmRules below.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


class RiskVeto(Exception):
    """Raised when a proposed order would violate a prop-firm rule."""


@dataclass(frozen=True)
class PropFirmRules:
    """Per-account-type rules. Numbers from docs/runbooks/prop_firm_rules.md.

    The bot enforces these *before* sending the order. Risk vetoes raise
    `RiskVeto` and the order is dropped — the router never sees it.
    """

    account_label: str
    daily_loss_limit: float        # absolute USD; positive number, breach when realized+open <= -DLL
    trailing_max_drawdown: float   # absolute USD from high-water mark
    max_contracts: int             # hard cap on net position size
    eod_flat_required: bool        # some funded accts forbid overnight holds
    starting_balance: float
    # Per-trade controls — enforced via worst_case_loss passed to check_order.
    max_loss_per_trade: float = 150.0          # default, normal-confluence trades
    max_loss_per_trade_high_conf: float = 200.0  # 2-lot upsize on ≥2-family confluence
    # Trade-count cap. Resets only on manual_reset() call.
    max_trades_per_session: int = 3


@dataclass
class PropFirmRisk:
    rules: PropFirmRules
    realized_pnl_today: float = 0.0
    open_pnl: float = 0.0
    high_water_mark: float = 0.0
    session_date: date = field(default_factory=date.today)
    trades_taken: int = 0   # incremented by record_trade(); resets only on manual_reset()

    def __post_init__(self) -> None:
        if self.high_water_mark == 0.0:
            self.high_water_mark = self.rules.starting_balance

    @property
    def session_pnl(self) -> float:
        return self.realized_pnl_today + self.open_pnl

    @property
    def equity(self) -> float:
        return self.rules.starting_balance + self.session_pnl

    def update_market(self, open_pnl: float) -> None:
        self.open_pnl = open_pnl
        self.high_water_mark = max(self.high_water_mark, self.equity)

    def on_fill(self, realized_delta: float) -> None:
        self.realized_pnl_today += realized_delta
        self.high_water_mark = max(self.high_water_mark, self.equity)

    def check_order(
        self,
        *,
        net_position_after: int,
        worst_case_loss: float,
        high_confluence: bool = False,
        max_loss_override: float | None = None,
        exempt_trade_count: bool = False,
    ) -> None:
        """Raise RiskVeto if the order would breach any rule.

        worst_case_loss is the max additional loss USD this order could cause
        (typically: stop_distance_in_ticks * tick_value * size + commissions).

        high_confluence=True applies the elevated per-trade loss cap
        (max_loss_per_trade_high_conf). Coordinator sets this when the
        ConfluenceGate fires with ≥2 distinct strategy families agreeing.

        max_loss_override (USD) replaces the per-trade cap for THIS order only
        — used by the level-reclaim reversal ($250 PD / $500 PW-PM).

        exempt_trade_count=True skips the 3-trades/session check (the reversal
        setup is exempt from that throttle). DLL / MLL / contract cap are
        ALWAYS enforced — never exempt.
        """
        # 1. Trade-count cap (resets only on manual_reset()). The level-reclaim
        #    reversal is exempt — it must be able to fire after the ORB ladder
        #    has spent the session budget.
        if not exempt_trade_count and self.trades_taken >= self.rules.max_trades_per_session:
            raise RiskVeto(
                f"trade count {self.trades_taken} ≥ session cap "
                f"{self.rules.max_trades_per_session} — manual reset required"
            )

        # 2. Per-trade loss cap (tighter than DLL; per-trade kill switch).
        if max_loss_override is not None:
            per_trade_cap = max_loss_override
        elif high_confluence:
            per_trade_cap = self.rules.max_loss_per_trade_high_conf
        else:
            per_trade_cap = self.rules.max_loss_per_trade
        if worst_case_loss > per_trade_cap:
            raise RiskVeto(
                f"worst-case loss ${worst_case_loss:.2f} > per-trade cap "
                f"${per_trade_cap:.2f} ({'high-conf' if high_confluence else 'normal'})"
            )

        # 3. Net position cap.
        if abs(net_position_after) > self.rules.max_contracts:
            raise RiskVeto(
                f"net position {net_position_after} exceeds max_contracts "
                f"{self.rules.max_contracts}"
            )

        # 4. Daily loss limit.
        projected_session_pnl = self.session_pnl - worst_case_loss
        if projected_session_pnl <= -self.rules.daily_loss_limit:
            raise RiskVeto(
                f"worst-case session pnl {projected_session_pnl:.2f} would breach "
                f"DLL {-self.rules.daily_loss_limit:.2f}"
            )

        # 5. Trailing max drawdown.
        projected_equity = self.equity - worst_case_loss
        drawdown = self.high_water_mark - projected_equity
        if drawdown >= self.rules.trailing_max_drawdown:
            raise RiskVeto(
                f"worst-case drawdown {drawdown:.2f} would breach trailing MLL "
                f"{self.rules.trailing_max_drawdown:.2f}"
            )

    def record_trade(self) -> None:
        """Increment the trade counter. Call after the router successfully places an order."""
        self.trades_taken += 1

    def manual_reset(self) -> None:
        """Operator-triggered reset of the trade counter (and intraday PnL).
        Use this to resume trading after the daily cap is hit.
        """
        self.trades_taken = 0
        self.realized_pnl_today = 0.0
        self.open_pnl = 0.0
        self.session_date = date.today()
