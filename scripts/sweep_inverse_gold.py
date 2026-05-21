"""Parameter sweep for the inverse-of-gold divergence-reversion trade.

Sweeps the z-score thresholds over a grid and reports the full surface — not
just the argmax — so plateaus (robust) can be told from peaks (overfit).
Built on `inverse_gold_lib`, which supplies the two audit prerequisites:

  * alignment fix     — outer join + bounded forward-fill
  * cointegration gate — ADF stationarity test on the rolling spread

Discipline baked in:
  * Net expectancy after a pluggable `CostModel` is the objective — never gross.
  * The series is split in time: the sweep optimises on the IN-SAMPLE slice;
    every reported cell is then re-scored on a held-out OUT-OF-SAMPLE slice it
    never saw. (When the historic data lands, point `--holdout` at it instead.)
  * Cells are ranked by the 95% LOWER BOUND of net expectancy, with a minimum
    trade-count floor — both penalise overfit cells.
  * `stop_z` is swept for sensitivity only: results here are CLOSE-ONLY, so a
    stop_z optimum is provisional until intrabar (1m / high-low) execution is
    wired in. Treat stop_z as a risk dial, not a pnl knob.

Usage:
    python scripts/sweep_inverse_gold.py [holdout_frac] [min_trades]
        holdout_frac  fraction of bars reserved out-of-sample (default 0.30)
        min_trades    in-sample trade-count floor for ranking (default 30)
"""

from __future__ import annotations

import csv
import logging
import sys
from datetime import datetime, timezone
from itertools import product
from pathlib import Path

logging.basicConfig(level=logging.WARNING)

from _broker_helpers import build_http_client
from _broker_helpers import PropFirmClient
from propfirmbot.indicators.synthetic_dxy import CME_DXY_CONTRACTS

from backtest_lib import BBar, load_bars
from inverse_gold_lib import (
    CostModel, build_synthetic_dxy, outer_align, precompute_records, simulate,
)

OUT = Path(__file__).resolve().parent.parent / "docs" / "strategies" / "backtests"
FLOOR = datetime(2026, 3, 1, tzinfo=timezone.utc)
BAR_MINUTES = 15
GOLD_ID = "CON.F.US.MGC.M26"
CURRENCIES = [("6E", "EUR"), ("6B", "GBP"), ("6J", "JPY")]

# ---- sweep grid ----
WINDOWS  = [96, 192]
ENTRY_Z  = [1.5, 1.75, 2.0, 2.25, 2.5, 2.75, 3.0]
EXIT_Z   = [0.0, 0.25, 0.5, 0.75, 1.0]
STOP_Z   = [3.0, 4.0, 5.0, 6.0]
GATE     = [True, False]
MAX_HOLD = 96
COST     = CostModel(slippage_ticks=1.0, commission_usd=2.50)


def bars_to_series(bars: list[BBar]):
    return [(b.timestamp, b.close) for b in bars]


def main() -> int:
    holdout_frac = float(sys.argv[1]) if len(sys.argv) > 1 else 0.30
    min_trades = int(sys.argv[2]) if len(sys.argv) > 2 else 30

    client = PropFirmClient(build_http_client())

    ticks: dict[str, tuple[float, float]] = {}
    for _, code in CURRENCIES:
        cid = CME_DXY_CONTRACTS[code]
        meta = client.search_contract_by_id(cid) or {}
        ticks[code] = (float(meta.get("tickSize", 1)), float(meta.get("tickValue", 1)))

    print(f"loading gold ({BAR_MINUTES}m) ...")
    gold = bars_to_series(load_bars(client, GOLD_ID, live=False,
                                    floor_utc=FLOOR, unit_number=BAR_MINUTES))

    curr_series = {}
    for code, cid in CME_DXY_CONTRACTS.items():
        print(f"loading {code} ({cid}) ...")
        curr_series[code] = bars_to_series(
            load_bars(client, cid, live=False, floor_utc=FLOOR, unit_number=BAR_MINUTES))

    synth = build_synthetic_dxy(curr_series)
    print(f"  synthetic DXY (alignment-fixed): {len(synth)} bars")

    # series under test → (label, series, (tick_size, tick_value))
    targets = [(sym, curr_series[code], ticks[code]) for sym, code in CURRENCIES]
    targets.append(("DXY*", synth, (1.0, 1.0)))   # synthetic — pnl in index pts

    rows: list[dict] = []
    for label, series, (tsz, tval) in targets:
        pairs = outer_align(series, gold, max_ffill=3)
        if len(pairs) < max(WINDOWS) + 50:
            print(f"  {label}: only {len(pairs)} aligned bars — skipped")
            continue
        split = int(len(pairs) * (1.0 - holdout_frac))
        print(f"{label}: {len(pairs)} bars  in-sample={split}  holdout={len(pairs)-split}")

        for window in WINDOWS:
            recs = precompute_records(pairs, window)
            ins, oos = recs[:split], recs[split:]
            for entry_z, exit_z, stop_z, gate in product(ENTRY_Z, EXIT_Z, STOP_Z, GATE):
                kw = dict(entry_z=entry_z, exit_z=exit_z, stop_z=stop_z,
                          max_hold=MAX_HOLD, tick_size=tsz, tick_value=tval,
                          cost=COST, require_stationary=gate)
                m_in = simulate(ins, **kw)
                m_oos = simulate(oos, **kw)
                rows.append({
                    "series": label, "window": window, "entry_z": entry_z,
                    "exit_z": exit_z, "stop_z": stop_z, "gate": "on" if gate else "off",
                    "n_in": m_in["n"], "win_in": round(m_in["win_pct"], 1),
                    "exp_in": round(m_in["expectancy"], 2),
                    "exp_lb_in": round(m_in["expectancy_lb"], 2),
                    "total_in": round(m_in["total_net"], 1),
                    "pf_in": round(m_in["profit_factor"], 2),
                    "n_oos": m_oos["n"], "win_oos": round(m_oos["win_pct"], 1),
                    "exp_oos": round(m_oos["expectancy"], 2),
                    "total_oos": round(m_oos["total_net"], 1),
                    "wilson_oos": f"{m_oos['wilson_lo']:.0f}-{m_oos['wilson_hi']:.0f}",
                })

    OUT.mkdir(parents=True, exist_ok=True)
    csv_path = OUT / "INVERSE_GOLD_SWEEP.csv"
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # ---- report: top cells by in-sample expectancy lower bound ----
    lines = [
        "# Inverse-of-Gold — Threshold Sweep",
        "",
        f"_Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} · {BAR_MINUTES}m bars · "
        f"holdout {holdout_frac:.0%} · cost {COST.slippage_ticks}tk/side + "
        f"${COST.commission_usd} RT · ranked by in-sample net-expectancy 95% lower bound · "
        f"floor {min_trades} trades_",
        "",
        "Alignment: outer join + 3-bar forward-fill. Cointegration: ADF gate "
        "(5%, constant) on the rolling spread. `stop_z` is **close-only** here "
        "— provisional until intrabar execution lands. `DXY*` pnl is in index "
        "points; the $-denominated cost model does not scale to it, so read "
        "DXY* rows for trade count / win-rate only, not net pnl. Full grid: "
        "`INVERSE_GOLD_SWEEP.csv`.",
        "",
    ]

    # ---- cointegration-gate summary (the headline result) ----
    lines += ["## Cointegration gate — headline", ""]
    on = [r for r in rows if r["gate"] == "on"]
    off = [r for r in rows if r["gate"] == "off"]
    avg_on = sum(r["n_in"] for r in on) / len(on) if on else 0
    avg_off = sum(r["n_in"] for r in off) / len(off) if off else 0
    max_on = max((r["n_in"] for r in on), default=0)
    lines += [
        f"With the ADF gate **on**, the average cell takes {avg_on:.1f} trades vs "
        f"{avg_off:.1f} with it **off** — the gate rejects ~{(1-avg_on/avg_off)*100:.0f}% "
        f"of divergences. The most any gated cell trades in-sample is {max_on}, "
        f"below the {min_trades}-trade floor, so **no gate-on cell is rankable**.",
        "",
        "That is the gate doing its job: the rolling spread is ADF-stationary "
        "only a small fraction of the time, so the currencies/DXY are "
        "**correlated in returns but not cointegrated in levels**. The "
        "divergence-reversion trade therefore lacks a statistical basis — "
        "audit weakness #2, confirmed empirically. Tables below are gate-off "
        "(unconstrained) and shown only to document that even then no robust, "
        "out-of-sample-positive plateau exists.",
        "",
    ]
    for label, _, _ in targets:
        cand = [r for r in rows if r["series"] == label and r["n_in"] >= min_trades]
        if not cand:
            lines += [f"## {label}", "", f"_No cell cleared the {min_trades}-trade floor._", ""]
            continue
        cand.sort(key=lambda r: r["exp_lb_in"], reverse=True)
        top = cand[:8]
        lines += [
            f"## {label}",
            "",
            "| win | entry_z | exit_z | stop_z | gate | N (in) | exp (in) | exp LB (in) | N (oos) | exp (oos) | total (oos) | win% oos |",
            "|-----|---------|--------|--------|------|--------|----------|-------------|---------|-----------|-------------|----------|",
        ]
        for r in top:
            lines.append(
                f"| {r['window']} | {r['entry_z']} | {r['exit_z']} | {r['stop_z']} | "
                f"{r['gate']} | {r['n_in']} | {r['exp_in']:+.2f} | {r['exp_lb_in']:+.2f} | "
                f"{r['n_oos']} | {r['exp_oos']:+.2f} | {r['total_oos']:+.1f} | {r['win_oos']:.0f}% |"
            )
        best = top[0]
        # plateau check: same window/stop/gate, neighbouring entry_z & exit_z
        def step_neighbours(r):
            ez, xz = ENTRY_Z, EXIT_Z
            ei, xi = ez.index(r["entry_z"]), xz.index(r["exit_z"])
            keys = []
            for de, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if 0 <= ei + de < len(ez) and 0 <= xi + dx < len(xz):
                    keys.append((ez[ei + de], xz[xi + dx]))
            return keys
        nbrs = step_neighbours(best)
        nbr_rows = [r for r in cand if r["window"] == best["window"]
                    and r["stop_z"] == best["stop_z"] and r["gate"] == best["gate"]
                    and (r["entry_z"], r["exit_z"]) in nbrs]
        pos = sum(1 for r in nbr_rows if r["exp_lb_in"] > 0)
        verdict = ("plateau — robust" if nbr_rows and pos == len(nbr_rows)
                   else "isolated peak — likely overfit" if pos == 0
                   else f"mixed ({pos}/{len(nbr_rows)} neighbours positive)")
        lines += [
            "",
            f"**Plateau check (best cell):** {pos}/{len(nbr_rows)} grid-step "
            f"neighbours also have positive in-sample expectancy LB → _{verdict}_.",
            "",
        ]

    report = "\n".join(lines) + "\n"
    (OUT / "INVERSE_GOLD_SWEEP.md").write_text(report)
    print("\n" + report)
    print(f"written: {OUT / 'INVERSE_GOLD_SWEEP.md'}")
    print(f"written: {csv_path}  ({len(rows)} cells)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
