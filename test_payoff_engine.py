"""Tests for the payoff engine. Run with:  python -m pytest

The expected answers below are typed in from working on paper, NOT copied
from the program's output. Redo each one by hand before the demo.
All use lot size 65, so changing the setting won't break them.
"""

import pytest

import payoff_engine
from payoff_engine import UNLIMITED, analyze, payoff_curve, profit_per_unit


def leg(action, kind, strike, premium, lots=1):
    return {"action": action, "type": kind, "strike": strike, "premium": premium, "lots": lots}


def trade(*legs):
    return {"underlying": "NIFTY", "legs": list(legs)}


# name, legs, breakevens, per-unit (profit, loss), position (profit, loss)
STRATEGIES = [
    # Loss = premium 150. Breakeven = 24000 + 150. Position: 150 x 65.
    ("1 buy call", [leg("buy", "call", 24000, 150)],
     [24150], (UNLIMITED, 150), (UNLIMITED, 9750)),

    # Exact opposite of 1.
    ("2 sell call", [leg("sell", "call", 24000, 150)],
     [24150], (150, UNLIMITED), (9750, UNLIMITED)),

    # Best case NIFTY = 0: 24000 - 140 = 23860. Breakeven = 24000 - 140.
    ("3 buy put", [leg("buy", "put", 24000, 140)],
     [23860], (23860, 140), (1550900, 9100)),

    # Exact opposite of 3. Loss is huge but NOT unlimited.
    ("4 sell put", [leg("sell", "put", 24000, 140)],
     [23860], (140, 23860), (9100, 1550900)),

    # Total premium 150 + 140 = 290. Breakevens 24000 -/+ 290.
    ("5 buy straddle", [leg("buy", "call", 24000, 150), leg("buy", "put", 24000, 140)],
     [23710, 24290], (UNLIMITED, 290), (UNLIMITED, 18850)),

    # Exact opposite of 5.
    ("6 sell straddle", [leg("sell", "call", 24000, 150), leg("sell", "put", 24000, 140)],
     [23710, 24290], (290, UNLIMITED), (18850, UNLIMITED)),

    # Total premium 80 + 70 = 150. Breakevens 23800 - 150 and 24200 + 150.
    ("7 buy strangle", [leg("buy", "call", 24200, 80), leg("buy", "put", 23800, 70)],
     [23650, 24350], (UNLIMITED, 150), (UNLIMITED, 9750)),

    # Exact opposite of 7.
    ("8 sell strangle", [leg("sell", "call", 24200, 80), leg("sell", "put", 23800, 70)],
     [23650, 24350], (150, UNLIMITED), (9750, UNLIMITED)),

    # 2 lots = 130 units. 120 x 130 = 15600. Breakeven doesn't depend on lots.
    ("9 buy call, 2 lots", [leg("buy", "call", 24200, 120, 2)],
     [24320], (UNLIMITED, 120), (UNLIMITED, 15600)),

    # Premium 200.50 + 180.25 = 380.75. 3 lots = 195 units: 380.75 x 195.
    ("10 sell straddle, 3 lots, decimals",
     [leg("sell", "call", 23500, 200.5, 3), leg("sell", "put", 23500, 180.25, 3)],
     [23119.25, 23880.75], (380.75, UNLIMITED), (74246.25, UNLIMITED)),
]


@pytest.mark.parametrize("name,legs,breakevens,per_unit,position", STRATEGIES,
                         ids=[s[0] for s in STRATEGIES])
def test_strategy(name, legs, breakevens, per_unit, position):
    result = analyze(trade(*legs), lot_size=65)
    assert result["breakevens"] == breakevens
    assert (result["per_unit"]["max_profit"], result["per_unit"]["max_loss"]) == per_unit
    assert (result["position"]["max_profit"], result["position"]["max_loss"]) == position


# ---- Tricky cases ----------------------------------------------------
def test_right_direction_can_still_lose():
    assert profit_per_unit([leg("buy", "call", 24000, 150)], 24100) == -50


def test_uneven_lots():
    # Buy 1 call + 2 puts at 24000. Premium 100 + 2 x 100 = 300.
    # Puts gain 2 per point, so the lower breakeven is only 150 away.
    result = analyze(trade(leg("buy", "call", 24000, 100, 1), leg("buy", "put", 24000, 100, 2)), 65)
    assert result["breakevens"] == [23850, 24300]
    assert result["position"]["max_loss"] == 19500


def test_sold_call_covered_by_bought_call_is_limited():
    # Pay 150, receive 60: cost 90. Strikes 200 apart: best = 200 - 90.
    result = analyze(trade(leg("buy", "call", 24000, 150), leg("sell", "call", 24200, 60)), 65)
    assert result["per_unit"] == {"max_profit": 110, "max_loss": 90}
    assert result["breakevens"] == [24090]


def test_lot_size_is_one_setting(monkeypatch):
    monkeypatch.setattr(payoff_engine, "NIFTY_LOT_SIZE", 100)
    one_call = trade(leg("buy", "call", 24000, 150))
    assert analyze(one_call)["position"]["max_loss"] == 15000
    assert min(payoff_curve(one_call)[1]) == -15000


def test_chart_points_include_strikes_and_breakevens():
    prices, profits = payoff_curve(trade(leg("buy", "call", 24005, 150.55)), lot_size=65)
    assert profits[prices.index(24155.55)] == 0
    assert 24005 in prices


@pytest.mark.parametrize("bad", [
    {}, {"underlying": "NIFTY", "legs": []},
    {"underlying": "BANKNIFTY", "legs": [leg("buy", "call", 24000, 150)]},
    trade(leg("hold", "call", 24000, 150)), trade(leg("buy", "future", 24000, 150)),
    trade(leg("buy", "call", "24000", 150)), trade(leg("buy", "call", 24000, -5)),
    trade(leg("buy", "call", 24000, 150, 0)), trade(leg("buy", "call", 24000, 150, 1.5)),
])
def test_bad_input_gives_clear_error(bad):
    with pytest.raises(ValueError):
        analyze(bad)
