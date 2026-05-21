"""DxyConfluenceORB — two-session ORB with synthetic-DXY confluence."""

from __future__ import annotations

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from propfirmbot.strategy.base import Bar, Side
from propfirmbot.strategy.dxy_orb import DxyConfluenceORB, _LONG, _SHORT

ET = ZoneInfo("America/New_York")
ACCT = 111
MGC = "CON.F.US.MGC.M26"


def _bar(h: int, m: int, *, hi: float, lo: float, close: float,
         day: int = 17) -> Bar:
    ts = datetime(2026, 5, day, h, m, tzinfo=ET)
    return Bar(timestamp=ts, open=close, high=hi, low=lo, close=close, volume=10)


def _strat(**kw) -> DxyConfluenceORB:
    base = dict(account_id=ACCT, contract_id=MGC, level_pt_extend=False)
    base.update(kw)
    return DxyConfluenceORB(**base)


def _feed(strat: DxyConfluenceORB, mgc: Bar, dxy: Bar | None):
    if dxy is not None:
        strat.on_reference_bar(dxy)
    return strat.on_bar("15m", mgc)


def _feed5(strat: DxyConfluenceORB, mgc: Bar, dxy: Bar | None):
    """Feed a 5-minute bar (drives the retest-and-reclaim path)."""
    if dxy is not None:
        strat.on_reference_bar(dxy)
    return strat.on_bar("5m", mgc)


# DXY bars: bottom-most DXY ORB (20:00) low = 98.90. A long is confirmed only
# when the DXY close prints below 98.90.
def _dxy(h: int, m: int, *, hi: float, lo: float, close: float) -> Bar:
    return Bar(timestamp=datetime(2026, 5, 17, h, m, tzinfo=ET),
               open=close, high=hi, low=lo, close=close, volume=0)


# Geometry used across the long tests:
#   ORB1 18:00  -> 3207..3210  (upper)
#   ORB2 20:00  -> 3202..3205  (bottom-most)
#   long play1 = 3205.0, play2 = 3207.0; fixed-risk stop = entry - 10pt
def _run_long(strat: DxyConfluenceORB, dxy_close_2030: float, dxy_close_2045: float):
    intents = []
    seq = [
        (_bar(18, 0, hi=3210, lo=3207, close=3208), _dxy(18, 0, hi=99.20, lo=99.05, close=99.10)),
        (_bar(20, 0, hi=3205, lo=3202, close=3203), _dxy(20, 0, hi=99.05, lo=98.90, close=98.95)),
        (_bar(20, 15, hi=3205, lo=3203, close=3204), _dxy(20, 15, hi=99.0, lo=98.9, close=98.95)),
        (_bar(20, 30, hi=3207, lo=3204, close=3206),
         _dxy(20, 30, hi=99.0, lo=98.7, close=dxy_close_2030)),
        (_bar(20, 45, hi=3209, lo=3206, close=3208),
         _dxy(20, 45, hi=99.0, lo=98.7, close=dxy_close_2045)),
    ]
    for mgc, dxy in seq:
        out = _feed(strat, mgc, dxy)
        if out is not None:
            intents.append(out)
    return intents


def test_long_ladder_levels_and_rr():
    """Both rungs fire with DXY confirmed; entries/stops/PTs match the 2:1 design."""
    intents = _run_long(_strat(), dxy_close_2030=98.80, dxy_close_2045=98.80)
    assert len(intents) == 2
    p1, p2 = intents

    assert p1.side is Side.BUY and p2.side is Side.BUY
    # play 1 — entry = top of bottom-most ORB; stop = entry - 10pt fixed risk.
    assert p1.stop_loss_price == 3195.0       # 3205 - 10
    assert p1.take_profit_price == 3225.0     # 3205 + 2 * 10
    # play 2 — entry = bottom of the ORB above it; own fixed-risk stop.
    assert p2.stop_loss_price == 3197.0       # 3207 - 10
    assert p2.take_profit_price == 3227.0     # 3207 + 2 * 10
    assert "play1" in p1.note and "play2" in p2.note


def test_intent_carries_oco_bracket_ticks():
    p1, p2 = _run_long(_strat(), dxy_close_2030=98.80, dxy_close_2045=98.80)
    assert p1.stop_loss_ticks == 100    # 10pt fixed risk / 0.1
    assert p1.take_profit_ticks == 200  # 20pt (2:1) / 0.1
    assert p2.stop_loss_ticks == 100
    assert p2.take_profit_ticks == 200


def test_dxy_tolerance_accepts_near_miss():
    """A DXY close that is a strict veto fires once a tolerance band covers it."""
    strict = _run_long(_strat(), dxy_close_2030=99.00, dxy_close_2045=99.00)
    assert strict == []                                  # strict: vetoed
    toler = _run_long(_strat(dxy_tolerance_pct=0.002),   # 0.2% band over 98.90
                      dxy_close_2030=99.00, dxy_close_2045=99.00)
    assert len(toler) == 2                               # near-miss now accepted


def test_dxy_veto_blocks_long_when_dollar_not_breaking_down():
    """DXY close above the bottom-most DXY ORB low (98.90) → hard veto, no fills."""
    intents = _run_long(_strat(), dxy_close_2030=99.00, dxy_close_2045=99.00)
    assert intents == []


def test_dxy_filter_off_lets_long_through():
    intents = _run_long(_strat(dxy_filter=False),
                        dxy_close_2030=99.00, dxy_close_2045=99.00)
    assert len(intents) == 2
    assert all(i.side is Side.BUY for i in intents)


def test_short_ladder_is_the_mirror():
    """Bottom-most ORB1, upper ORB2; price breaks DOWN → short ladder fires."""
    strat = _strat()
    #   ORB1 18:00 -> 3202..3205 (bottom-most)
    #   ORB2 20:00 -> 3207..3210 (upper)
    # short play1 = upper.low 3207, play2 = bottom.high 3205, stop = 3210 + tick
    seq = [
        (_bar(18, 0, hi=3205, lo=3202, close=3204), _dxy(18, 0, hi=99.05, lo=98.90, close=98.95)),
        (_bar(20, 0, hi=3210, lo=3207, close=3209), _dxy(20, 0, hi=99.20, lo=99.05, close=99.10)),
        (_bar(20, 15, hi=3210, lo=3208, close=3208), _dxy(20, 15, hi=99.3, lo=99.1, close=99.20)),
        (_bar(20, 30, hi=3208, lo=3205, close=3206), _dxy(20, 30, hi=99.4, lo=99.2, close=99.30)),
        (_bar(20, 45, hi=3206, lo=3203, close=3204), _dxy(20, 45, hi=99.4, lo=99.2, close=99.30)),
    ]
    intents = [o for o in (_feed(strat, m, d) for m, d in seq) if o is not None]
    assert len(intents) == 2
    p1, p2 = intents
    assert p1.side is Side.SELL and p2.side is Side.SELL
    assert p1.stop_loss_price == 3217.0       # entry 3207 + 10pt fixed risk
    assert p1.take_profit_price == 3187.0     # 3207 - 2 * 10
    assert p2.take_profit_price == 3185.0     # entry 3205 - 2 * 10


def test_overlapping_orbs_collapse_to_single_play():
    """When the two ORBs overlap there is no gap — one play on the union range."""
    strat = _strat()
    # ORB1 3203..3208, ORB2 3201..3206 -> overlap; union 3201..3208
    seq = [
        (_bar(18, 0, hi=3208, lo=3203, close=3205), _dxy(18, 0, hi=99.2, lo=99.0, close=99.1)),
        (_bar(20, 0, hi=3206, lo=3201, close=3202), _dxy(20, 0, hi=99.1, lo=98.9, close=98.95)),
        (_bar(20, 15, hi=3206, lo=3204, close=3205), _dxy(20, 15, hi=99.0, lo=98.8, close=98.85)),
        (_bar(20, 30, hi=3210, lo=3205, close=3209), _dxy(20, 30, hi=99.0, lo=98.7, close=98.80)),
    ]
    intents = [o for o in (_feed(strat, m, d) for m, d in seq) if o is not None]
    assert len(intents) == 1                  # single-ORB mode → one rung only
    p = intents[0]
    assert p.side is Side.BUY
    assert "single-ORB" in p.note
    assert p.stop_loss_price == 3198.0        # entry = union high 3208 - 10pt


def test_trade_window_handles_midnight_and_same_day():
    pm = _strat()  # default evening window 20:15 -> 02:00 (crosses midnight)
    assert pm._in_trade_window(time(21, 0))
    assert pm._in_trade_window(time(1, 0))
    assert not pm._in_trade_window(time(12, 0))
    am = _strat(orb1_start=time(8, 0), orb1_end=time(8, 15),
                orb2_start=time(9, 30), orb2_end=time(9, 45),
                trade_start=time(9, 45), trade_end=time(12, 0))
    assert am._in_trade_window(time(10, 30))
    assert not am._in_trade_window(time(13, 0))
    assert not am._in_trade_window(time(1, 0))


def test_ny_morning_session_long_fires():
    """8:00 premarket + 9:30 cash-open ORBs, same-day 9:45->12:00 window."""
    strat = _strat(orb1_start=time(8, 0), orb1_end=time(8, 15),
                   orb2_start=time(9, 30), orb2_end=time(9, 45),
                   trade_start=time(9, 45), trade_end=time(12, 0))
    # ORB1 8:00 upper 3207..3210; ORB2 9:30 bottom-most 3202..3205.
    seq = [
        (_bar(8, 0, hi=3210, lo=3207, close=3208), _dxy(8, 0, hi=99.20, lo=99.05, close=99.10)),
        (_bar(9, 30, hi=3205, lo=3202, close=3203), _dxy(9, 30, hi=99.05, lo=98.90, close=98.95)),
        (_bar(9, 45, hi=3205, lo=3203, close=3204), _dxy(9, 45, hi=99.0, lo=98.9, close=98.95)),
        (_bar(10, 0, hi=3207, lo=3204, close=3206), _dxy(10, 0, hi=99.0, lo=98.7, close=98.80)),
        (_bar(10, 15, hi=3209, lo=3206, close=3208), _dxy(10, 15, hi=99.0, lo=98.7, close=98.80)),
    ]
    intents = [o for o in (_feed(strat, m, d) for m, d in seq) if o is not None]
    assert len(intents) == 2
    assert all(i.side is Side.BUY for i in intents)
    assert intents[0].stop_loss_price == 3195.0   # entry 3205 - 10pt


def test_no_fire_before_both_orbs_are_in():
    """With single-ORB phase OFF, a breakout bar before 20:15 cannot fire."""
    strat = _strat(allow_single_orb_phase=False)
    out = _feed(strat, _bar(18, 0, hi=3205, lo=3202, close=3204),
                _dxy(18, 0, hi=99.1, lo=98.9, close=98.95))
    assert out is None
    out = _feed(strat, _bar(19, 0, hi=3220, lo=3210, close=3219),
                _dxy(19, 0, hi=99.0, lo=98.7, close=98.80))
    assert out is None                        # ORB2 not recorded yet


def test_orb1_only_phase_fires_long_then_carries_forward_to_layered():
    """With allow_single_orb_phase (default), a fresh cross of ORB1.high before
    20:15 fires an ORB1-only long. When ORB2 forms and the layered ladder
    rebuilds, the equivalent rung is marked fired (no re-fire), and the
    second-rung entry (upper.low) fires fresh on a later breakout."""
    strat = _strat()
    seq = [
        # ORB1 18:00 -> 3202..3205 (becomes bottom-most once ORB2 prints higher)
        (_bar(18, 0, hi=3205, lo=3202, close=3203), _dxy(18, 0, hi=99.05, lo=98.90, close=98.95)),
        # 18:15 ORB closes; build single-ORB ladder. This bar's close < ORB1.high
        # so no commit yet.
        (_bar(18, 15, hi=3205, lo=3203, close=3204), _dxy(18, 15, hi=99.0, lo=98.9, close=98.95)),
        # 18:30 fresh cross up through ORB1.high=3205, DXY confirmed → fires long.
        (_bar(18, 30, hi=3208, lo=3204, close=3207), _dxy(18, 30, hi=99.0, lo=98.7, close=98.80)),
        # 20:00 ORB2 forms above ORB1: 3207..3210 (upper). ORB1 stays bottom-most.
        (_bar(20, 0, hi=3210, lo=3207, close=3209), _dxy(20, 0, hi=98.85, lo=98.70, close=98.75)),
        # 20:15 layered ladder built; play1 entry = ORB1.high = 3205 — already
        # fired in the single-ORB phase, so it should NOT re-fire here.
        (_bar(20, 15, hi=3209, lo=3207, close=3208), _dxy(20, 15, hi=98.85, lo=98.7, close=98.75)),
        # 20:30 close above play2 entry = upper.low = 3207 → fires play2 fresh.
        # DXY close must be strictly below DXY ORB2.low (=98.70) post-rebuild.
        (_bar(20, 30, hi=3212, lo=3207, close=3211), _dxy(20, 30, hi=98.8, lo=98.5, close=98.55)),
    ]
    intents = [o for o in (_feed(strat, m, d) for m, d in seq) if o is not None]
    assert len(intents) == 2, [(i.note,) for i in intents]
    assert intents[0].side is Side.BUY
    # First fire is the ORB1-only rung — entry-side info encoded in the note.
    assert "ORB1-only" in intents[0].note
    # Second fire is the layered play 2 (upper.low = 3207).
    assert "layered" in intents[1].note
    assert "play2" in intents[1].note


def test_orb1_only_phase_uses_dxy_orb1_alone_for_confluence():
    """During the ORB1-only phase the DXY check uses DXY ORB1 only (DXY ORB2
    does not exist yet). A DXY close below DXY ORB1 low confirms the long."""
    strat = _strat()
    out1 = _feed(strat, _bar(18, 0, hi=3205, lo=3202, close=3203),
                 _dxy(18, 0, hi=99.05, lo=98.90, close=98.95))
    assert out1 is None
    out2 = _feed(strat, _bar(18, 15, hi=3205, lo=3203, close=3204),
                 _dxy(18, 15, hi=99.0, lo=98.9, close=98.95))
    assert out2 is None
    # DXY close 98.85 < DXY ORB1.low 98.90 → confirms long.
    out3 = _feed(strat, _bar(18, 30, hi=3208, lo=3204, close=3207),
                 _dxy(18, 30, hi=99.0, lo=98.7, close=98.85))
    assert out3 is not None
    assert out3.side is Side.BUY
    assert "ORB1-only" in out3.note


# ---- 5m retest-and-reclaim on a missed entry --------------------------------
def _missed_long_strat(**kw) -> tuple[DxyConfluenceORB, object]:
    """Run the standard long sequence so both rungs fire, then mark them
    `missed` — simulating warmup having reconstructed fired-but-not-placed
    rungs. Returns (strat, state)."""
    strat = _strat(**kw)
    _run_long(strat, dxy_close_2030=98.80, dxy_close_2045=98.80)
    state = strat._states["2026-05-18"]
    for p in state.long_plays:
        p.missed = True
    return strat, state


def _mgc5(h: int, m: int, *, hi: float, lo: float, close: float) -> Bar:
    ts = datetime(2026, 5, 17, h, m, tzinfo=ET)
    return Bar(timestamp=ts, open=close, high=hi, low=lo, close=close, volume=3)


def _dxy5(h: int, m: int, *, close: float) -> Bar:
    return Bar(timestamp=datetime(2026, 5, 17, h, m, tzinfo=ET),
               open=close, high=close + 0.1, low=close - 0.1, close=close, volume=0)


def test_retest_reclaim_fires_missed_long():
    """A 5m bar that dips to the ORB level and closes back above it enters the
    missed long; the note flags it as a 5m retest."""
    strat, _ = _missed_long_strat()
    # 21:00 — 30 min after play1's miss; dips to 3204 (≤ entry 3205), reclaims
    # at 3207; DXY 98.80 confirms.
    out = _feed5(strat, _mgc5(21, 0, hi=3208, lo=3204, close=3207),
                 _dxy5(21, 0, close=98.80))
    assert out is not None
    assert out.side is Side.BUY
    assert "5m-retest" in out.note
    assert out.stop_loss_price == 3195.0       # entry 3205 - 10pt fixed risk


def test_retest_needs_close_through_the_level():
    """A 5m bar that touches the level but closes back below it does not fire."""
    strat, _ = _missed_long_strat()
    out = _feed5(strat, _mgc5(21, 0, hi=3206, lo=3203, close=3204.5),
                 _dxy5(21, 0, close=98.80))
    assert out is None                          # close 3204.5 < entry 3205


def test_retest_expires_after_window():
    """Past retest_window_min the missed rung is no longer retest-eligible."""
    strat, _ = _missed_long_strat(retest_window_min=90)
    # 23:00 is 150 min after play1's 20:30 miss — beyond the 90-min window.
    out = _feed5(strat, _mgc5(23, 0, hi=3208, lo=3204, close=3207),
                 _dxy5(23, 0, close=98.80))
    assert out is None


def test_retest_disabled_never_fires():
    strat, _ = _missed_long_strat(retest_enabled=False)
    out = _feed5(strat, _mgc5(21, 0, hi=3208, lo=3204, close=3207),
                 _dxy5(21, 0, close=98.80))
    assert out is None


def test_retest_ignores_live_fired_rung():
    """A rung fired live (missed flag NOT set) is never re-entered on a retest."""
    strat = _strat()
    _run_long(strat, dxy_close_2030=98.80, dxy_close_2045=98.80)
    # no .missed marking — these are treated as genuine live fills
    out = _feed5(strat, _mgc5(21, 0, hi=3208, lo=3204, close=3207),
                 _dxy5(21, 0, close=98.80))
    assert out is None


def test_retest_still_respects_dxy_veto():
    """The retest entry is still gated by DXY confluence."""
    strat, _ = _missed_long_strat()
    # Reclaim geometry is valid, but DXY at 99.50 is far above its ORB low.
    out = _feed5(strat, _mgc5(21, 0, hi=3208, lo=3204, close=3207),
                 _dxy5(21, 0, close=99.50))
    assert out is None


def test_retest_fires_only_once_per_rung():
    """Once a retest entry fires, that rung is consumed — a second qualifying
    5m bar does not re-enter it."""
    strat, _ = _missed_long_strat()
    first = _feed5(strat, _mgc5(21, 0, hi=3208, lo=3204, close=3207),
                   _dxy5(21, 0, close=98.80))
    assert first is not None
    second = _feed5(strat, _mgc5(21, 5, hi=3208, lo=3204, close=3207),
                    _dxy5(21, 5, close=98.80))
    # play1 consumed; play2 entry is 3207 and close 3207 is not > 3207.
    assert second is None


# ---- ORB3 — independent 21:00-21:10 breakout --------------------------------
def _orb3_strat(**kw):
    base = dict(orb3_enabled=True, dxy_filter=False,
                orb3_start=time(21, 0), orb3_end=time(21, 10),
                trade_start=time(20, 15), trade_end=time(2, 0))
    base.update(kw)
    return _strat(**base)


def test_orb3_builds_from_5m_bars_and_fires_long_when_flat():
    strat = _orb3_strat()
    # ORB3 window 21:00-21:10 from two 5m bars → high 3210, low 3205.
    strat.on_bar("5m", _mgc5(21, 0, hi=3208, lo=3205, close=3206))
    strat.on_bar("5m", _mgc5(21, 5, hi=3210, lo=3206, close=3209))
    # 21:10 builds the ORB3 setup; no fresh cross yet.
    assert strat.on_bar("5m", _mgc5(21, 10, hi=3210, lo=3207, close=3209)) is None
    # 21:15 closes above ORB3 high 3210 → fresh cross → fires long.
    out = strat.on_bar("5m", _mgc5(21, 15, hi=3213, lo=3209, close=3212))
    assert out is not None and out.side is Side.BUY
    assert "orb3" in out.note


def test_orb3_stands_down_when_account_not_flat():
    strat = _orb3_strat()
    strat.account_flat = False          # a position is open
    strat.on_bar("5m", _mgc5(21, 0, hi=3208, lo=3205, close=3206))
    strat.on_bar("5m", _mgc5(21, 5, hi=3210, lo=3206, close=3209))
    strat.on_bar("5m", _mgc5(21, 10, hi=3210, lo=3207, close=3209))
    out = strat.on_bar("5m", _mgc5(21, 15, hi=3213, lo=3209, close=3212))
    assert out is None                  # flat-gated — no pyramiding


def test_orb3_fires_only_once_per_session():
    strat = _orb3_strat()
    for b in (_mgc5(21, 0, hi=3208, lo=3205, close=3206),
              _mgc5(21, 5, hi=3210, lo=3206, close=3209),
              _mgc5(21, 10, hi=3210, lo=3207, close=3209)):
        strat.on_bar("5m", b)
    assert strat.on_bar("5m", _mgc5(21, 15, hi=3213, lo=3209, close=3212)) is not None
    # a second qualifying bar does not re-enter
    assert strat.on_bar("5m", _mgc5(21, 20, hi=3215, lo=3211, close=3214)) is None


# ---- level-reclaim reversal -------------------------------------------------
def _arm_reversal(strat, *, direction, level, tier, extreme):
    """Manually arm a reversal on today's state (the arming chain itself is
    driven by a level-TP play exiting flat — exercised via _update_reversal_*)."""
    state = strat._state_for(datetime(2026, 5, 17, 21, 0, tzinfo=ET))
    state.rev_armed = True
    state.rev_dir = direction
    state.rev_level = level
    state.rev_tier = tier
    state.rev_extreme = extreme
    return state


def test_reversal_fires_long_on_5m_reclaim_pd_tier_qty1():
    strat = _strat(dxy_filter=False)
    _arm_reversal(strat, direction=_LONG, level=3400.0, tier="PD", extreme=3396.0)
    strat.account_flat = True
    out = strat.on_bar("5m", _mgc5(21, 30, hi=3403, lo=3399, close=3402))
    assert out is not None and out.side is Side.BUY
    assert "reversal" in out.note
    assert out.qty == 1                       # PD tier → 1 lot
    assert out.max_loss_override == 250.0
    assert out.exempt_trade_count is True


def test_reversal_pw_tier_is_two_lots_with_500_cap():
    strat = _strat(dxy_filter=False)
    _arm_reversal(strat, direction=_LONG, level=3400.0, tier="PW", extreme=3396.0)
    strat.account_flat = True
    out = strat.on_bar("5m", _mgc5(21, 30, hi=3403, lo=3399, close=3402))
    assert out is not None
    assert out.qty == 2                       # PW tier → 2 lots
    assert out.max_loss_override == 500.0


def test_reversal_min_risk_floor_widens_a_tight_stop():
    strat = _strat(dxy_filter=False)
    # test extreme only ~1pt below the reclaim close → structural risk < 7pt.
    _arm_reversal(strat, direction=_LONG, level=3400.0, tier="PD", extreme=3401.0)
    strat.account_flat = True
    out = strat.on_bar("5m", _mgc5(21, 30, hi=3403, lo=3400.5, close=3402))
    assert out is not None
    # 7pt floor → stop = entry 3402 - 7.0 = 3395.0
    assert out.stop_loss_price == 3395.0


def test_reversal_flat_gated():
    strat = _strat(dxy_filter=False)
    _arm_reversal(strat, direction=_LONG, level=3400.0, tier="PD", extreme=3396.0)
    strat.account_flat = False
    assert strat.on_bar("5m", _mgc5(21, 30, hi=3403, lo=3399, close=3402)) is None


def test_reversal_needs_close_through_the_level():
    strat = _strat(dxy_filter=False)
    _arm_reversal(strat, direction=_LONG, level=3400.0, tier="PD", extreme=3396.0)
    strat.account_flat = True
    # bar touches above but closes back below the level → no reclaim
    assert strat.on_bar("5m", _mgc5(21, 30, hi=3402, lo=3398, close=3399.5)) is None


def test_reversal_arms_after_level_touch_when_flat():
    """The arming chain: a pending reversal + price reaching the level +
    account flat → armed."""
    strat = _strat(dxy_filter=False)
    state = strat._state_for(datetime(2026, 5, 17, 21, 0, tzinfo=ET))
    state.rev_pending = True
    state.rev_dir = _LONG          # reversal long off a low
    state.rev_level = 3400.0
    state.rev_tier = "PD"
    strat.account_flat = True
    # a 5m bar trades down to the level → touched, then armed (flat)
    strat.on_bar("5m", _mgc5(21, 20, hi=3405, lo=3399, close=3401))
    assert state.rev_touched is True
    assert state.rev_armed is True


# ---- counter-direction entries with ORB1-locked fallback --------------------
def _counter_strat():
    # bridge off → direction commits only via the layered ladder; dxy off.
    return _strat(dxy_filter=False, allow_single_orb_phase=False)


# Geometry: ORB1 18:00 = 3200..3210 (upper), ORB2 20:00 = 3190..3198 (lower).
#   short play1 = upper.low 3200 ; long play1 = lower.high 3198
def _counter_seq_through_flip(strat):
    """Feed bars up to and including the counter-long flip. Returns the list
    of emitted intents."""
    seq = [
        _bar(18, 0,  hi=3198, lo=3190, close=3194),   # ORB1 (lower)
        _bar(20, 0,  hi=3210, lo=3200, close=3205),   # ORB2 (upper)
        _bar(20, 15, hi=3206, lo=3203, close=3204),   # ladder builds, no commit
        _bar(20, 30, hi=3204, lo=3195, close=3196),   # commit SHORT (locked)
        _bar(20, 45, hi=3203, lo=3196, close=3201),   # rally up → counter LONG flip
    ]
    return [o for o in (strat.on_bar("15m", b) for b in seq) if o is not None]


def test_counter_direction_long_fires_after_locked_short():
    strat = _counter_strat()
    intents = _counter_seq_through_flip(strat)
    # short play1 committed, then the counter long fired on the rally.
    assert len(intents) == 2
    assert intents[0].side is Side.SELL                 # ORB1-locked short
    assert intents[1].side is Side.BUY                  # counter-direction long
    assert "+counter" in intents[1].note
    st = strat._states["2026-05-18"]
    assert st.locked_direction == _SHORT
    assert st.counter_play is not None


def test_counter_loss_reverts_to_locked_and_locks_out():
    strat = _counter_strat()
    _counter_seq_through_flip(strat)
    st = strat._states["2026-05-18"]
    assert st.counter_play is not None
    # The counter long's broker bracket stops out — a losing round-trip; the
    # runner reports the broker-realized P&L via on_position_closed.
    strat.on_position_closed(-125.0)
    assert st.counter_locked_out is True
    assert st.counter_play is None
    assert st.direction == _SHORT                       # reverted to ORB1 lock
    # a later fresh long cross must NOT flip again (counter locked out).
    out = strat.on_bar("15m", _bar(21, 15, hi=3205, lo=3190, close=3203))
    assert out is None or out.side is Side.SELL


def test_counter_win_keeps_counter_direction_active():
    strat = _counter_strat()
    _counter_seq_through_flip(strat)
    st = strat._states["2026-05-18"]
    # The counter long hits its take-profit — a winning round-trip.
    strat.on_position_closed(250.0)
    assert st.counter_locked_out is False               # no lockout on a win
    assert st.counter_play is None
    assert st.direction == _LONG                        # counter stays active


def test_counter_flip_is_flat_gated():
    strat = _counter_strat()
    seq = [
        _bar(18, 0,  hi=3198, lo=3190, close=3194),
        _bar(20, 0,  hi=3210, lo=3200, close=3205),
        _bar(20, 15, hi=3206, lo=3203, close=3204),
        _bar(20, 30, hi=3204, lo=3195, close=3196),   # commit SHORT
    ]
    for b in seq:
        strat.on_bar("15m", b)
    strat.account_flat = False                          # a position is open
    # rally up through the long trigger — counter flip is flat-gated → no flip
    out = strat.on_bar("15m", _bar(20, 45, hi=3203, lo=3196, close=3201))
    assert out is None
    assert strat._states["2026-05-18"].direction == _SHORT
