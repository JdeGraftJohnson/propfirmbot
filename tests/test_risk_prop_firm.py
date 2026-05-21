"""The risk module is the gate to live trading. These tests are mandatory."""

from __future__ import annotations

import pytest

from propfirmbot.risk.prop_firm import PropFirmRisk, PropFirmRules, RiskVeto

# Combine 50K rules — sourced from docs/runbooks/prop_firm_rules.md
# Legacy DLL/MLL tests use worst-case losses up to ~2100; relax the per-trade
# cap on this fixture so those tests test what they say they test.
COMBINE_50K = PropFirmRules(
    account_label="Combine 50K",
    daily_loss_limit=1_000.0,
    trailing_max_drawdown=2_000.0,
    max_contracts=5,
    eod_flat_required=True,
    starting_balance=50_000.0,
    max_loss_per_trade=10_000.0,
    max_loss_per_trade_high_conf=10_000.0,
    max_trades_per_session=99,
)

# Operator's live config — strict per-trade & per-session caps.
OPERATOR_LIVE = PropFirmRules(
    account_label="paper live",
    daily_loss_limit=750.0,
    trailing_max_drawdown=2_000.0,
    max_contracts=5,
    eod_flat_required=False,
    starting_balance=50_000.0,
    max_loss_per_trade=200.0,
    max_loss_per_trade_high_conf=350.0,
    max_trades_per_session=3,
)


def test_per_trade_loss_cap_blocks_oversized_trade():
    risk = PropFirmRisk(rules=OPERATOR_LIVE)
    # 250 > normal cap 200
    with pytest.raises(RiskVeto, match="per-trade cap"):
        risk.check_order(net_position_after=1, worst_case_loss=250, high_confluence=False)
    # 350 == high-conf cap → ok
    risk.check_order(net_position_after=1, worst_case_loss=350, high_confluence=True)
    # 400 > high-conf cap 350
    with pytest.raises(RiskVeto, match="per-trade cap"):
        risk.check_order(net_position_after=1, worst_case_loss=400, high_confluence=True)


def test_session_trade_count_cap_blocks_after_max():
    risk = PropFirmRisk(rules=OPERATOR_LIVE)
    for _ in range(3):
        risk.check_order(net_position_after=1, worst_case_loss=100)
        risk.record_trade()
    with pytest.raises(RiskVeto, match="manual reset"):
        risk.check_order(net_position_after=1, worst_case_loss=100)


def test_manual_reset_clears_trade_counter():
    risk = PropFirmRisk(rules=OPERATOR_LIVE)
    for _ in range(3):
        risk.record_trade()
    with pytest.raises(RiskVeto, match="manual reset"):
        risk.check_order(net_position_after=1, worst_case_loss=100)
    risk.manual_reset()
    risk.check_order(net_position_after=1, worst_case_loss=100)


def test_max_contracts_veto():
    risk = PropFirmRisk(rules=COMBINE_50K)
    with pytest.raises(RiskVeto, match="max_contracts"):
        risk.check_order(net_position_after=6, worst_case_loss=100)


def test_dll_veto_when_worst_case_breaches():
    risk = PropFirmRisk(rules=COMBINE_50K, realized_pnl_today=-600.0)
    # 600 already lost; another 500 worst case would hit -1100, breaching -1000 DLL
    with pytest.raises(RiskVeto, match="DLL"):
        risk.check_order(net_position_after=1, worst_case_loss=500)


def test_dll_passes_inside_budget():
    risk = PropFirmRisk(rules=COMBINE_50K, realized_pnl_today=-200.0)
    risk.check_order(net_position_after=1, worst_case_loss=300)  # -500 total, still inside DLL


def test_trailing_drawdown_veto():
    risk = PropFirmRisk(rules=COMBINE_50K)
    risk.update_market(open_pnl=1_500.0)        # equity 51_500, hwm 51_500
    risk.update_market(open_pnl=0.0)            # close unrealized; equity 50_000
    risk.on_fill(realized_delta=1_500.0)        # bank it; equity 51_500, hwm 51_500
    # worst case 1_900 keeps drawdown < 2_000 -> ok
    risk.check_order(net_position_after=1, worst_case_loss=1_900)
    # worst case 2_100 -> drawdown 2_100 -> breach
    with pytest.raises(RiskVeto, match="MLL"):
        risk.check_order(net_position_after=1, worst_case_loss=2_100)
