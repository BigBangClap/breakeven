"""Breakeven - payoff engine.

Works out profit/loss AT EXPIRY for a list of option legs.
Brokerage, taxes and early exit are not included.

Main function:  analyze(trade)
"""

from functools import reduce
from math import gcd

# ---- SETTINGS ---------------------------------------------------------
NIFTY_LOT_SIZE = 65  # units in one lot. Check NSE, and change it only here.
# -----------------------------------------------------------------------

UNLIMITED = "unlimited"
TINY = 1e-9  # computers store decimals with tiny errors; treat this as zero


# ---- 1. Check the input ----------------------------------------------
def check_trade(trade):
    """Stop with a clear message if the trade is not in the agreed format."""
    if not isinstance(trade, dict):
        raise ValueError("The trade must be a dictionary (JSON object).")
    if trade.get("underlying") != "NIFTY":
        raise ValueError("Only NIFTY is supported.")
    legs = trade.get("legs")
    if not isinstance(legs, list) or not legs:
        raise ValueError("The trade needs at least one leg.")

    for number, leg in enumerate(legs, start=1):
        if not isinstance(leg, dict):
            raise ValueError(f"Leg {number}: must be a dictionary (JSON object).")
        if leg.get("action") not in ("buy", "sell"):
            raise ValueError(f"Leg {number}: action must be 'buy' or 'sell'.")
        if leg.get("type") not in ("call", "put"):
            raise ValueError(f"Leg {number}: type must be 'call' or 'put'.")
        for field in ("strike", "premium"):
            value = leg.get(field)
            if type(value) not in (int, float) or not 0 < value < float("inf"):
                raise ValueError(f"Leg {number}: {field} must be a number above 0.")
        if type(leg.get("lots")) is not int or leg["lots"] < 1:
            raise ValueError(f"Leg {number}: lots must be a whole number, 1 or more.")


# ---- 2. Profit/loss at one price -------------------------------------
def leg_profit(leg, price):
    """Profit/loss of ONE unit of one leg if NIFTY ends at this price."""
    if leg["type"] == "call":
        contract_pays = max(price - leg["strike"], 0)
    else:
        contract_pays = max(leg["strike"] - price, 0)

    buyer_profit = contract_pays - leg["premium"]
    return buyer_profit if leg["action"] == "buy" else -buyer_profit


def shared_lots(legs):
    """How many copies of the basic strategy this is.

    2-lot call + 2-lot put = 2 copies of a straddle.
    1-lot call + 2-lot put = 1 copy (the legs are uneven).
    """
    return reduce(gcd, [leg["lots"] for leg in legs])


def profit_per_unit(legs, price):
    """Profit/loss of one unit of the whole strategy at this price."""
    copies = shared_lots(legs)
    return sum(leg_profit(leg, price) * (leg["lots"] // copies) for leg in legs)


# ---- 3. Max profit, max loss, breakevens -----------------------------
def slope_far_right(legs):
    """Profit change per 1-point rise once NIFTY is above every strike.

    Only calls still move up there: bought calls gain, sold calls lose.
    """
    copies = shared_lots(legs)
    slope = 0
    for leg in legs:
        if leg["type"] == "call":
            direction = 1 if leg["action"] == "buy" else -1
            slope += direction * (leg["lots"] // copies)
    return slope


def corner_prices(legs):
    """Price 0 plus every strike. The profit line can only bend at these."""
    return [0] + sorted({leg["strike"] for leg in legs})


def find_breakevens(legs):
    """Every price where profit is exactly zero."""
    corners = corner_prices(legs)
    profits = [profit_per_unit(legs, price) for price in corners]
    answers = []

    # A strike can itself be a breakeven.
    for price, profit in zip(corners[1:], profits[1:]):
        if abs(profit) < TINY:
            answers.append(price)

    # Between two corners the line is straight, so if one end is a profit
    # and the other a loss, it crosses zero exactly once in between.
    for i in range(len(corners) - 1):
        left, right = profits[i], profits[i + 1]
        if (left > TINY and right < -TINY) or (left < -TINY and right > TINY):
            share = left / (left - right)
            answers.append(corners[i] + share * (corners[i + 1] - corners[i]))

    # Above the last strike the line continues forever at a fixed slope.
    slope, last = slope_far_right(legs), profits[-1]
    if (last < -TINY and slope > 0) or (last > TINY and slope < 0):
        answers.append(corners[-1] - last / slope)

    return sorted({round(price, 2) for price in answers})


def analyze(trade, lot_size=None):
    """The main function: trade in, all the answers out.

    max_loss is a positive number: 150 means "you can lose 150".
    """
    check_trade(trade)
    if lot_size is None:
        lot_size = NIFTY_LOT_SIZE
    legs = trade["legs"]
    units = shared_lots(legs) * lot_size

    profits = [profit_per_unit(legs, price) for price in corner_prices(legs)]
    slope = slope_far_right(legs)
    best = UNLIMITED if slope > 0 else max(max(profits), 0)
    worst = UNLIMITED if slope < 0 else max(-min(profits), 0)

    def scale(value, times):
        return value if value == UNLIMITED else round(value * times, 2)

    return {
        "underlying": trade["underlying"],
        "lot_size": lot_size,
        "total_units": units,
        "breakevens": find_breakevens(legs),
        "per_unit": {"max_profit": scale(best, 1), "max_loss": scale(worst, 1)},
        "position": {"max_profit": scale(best, units), "max_loss": scale(worst, units)},
    }


# ---- 4. Points for the chart -----------------------------------------
def payoff_curve(trade, low=None, high=None, step=10, lot_size=None):
    """Lists of NIFTY prices and the whole position's profit at each one."""
    check_trade(trade)
    if lot_size is None:
        lot_size = NIFTY_LOT_SIZE
    legs = trade["legs"]
    important = [leg["strike"] for leg in legs] + find_breakevens(legs)

    # Default range: every strike and breakeven, with room on both sides.
    room = max(500, (max(important) - min(important)) * 0.75)
    low = max(0, min(important) - room) if low is None else low
    high = max(important) + room if high is None else high
    if step <= 0 or not 0 <= low < high:
        raise ValueError("Need step above 0 and 0 <= low < high.")

    prices = {low + i * step for i in range(int((high - low) / step) + 1)}
    prices |= {high} | {p for p in important if low <= p <= high}
    prices = sorted(prices)
    units = shared_lots(legs) * lot_size
    return prices, [round(profit_per_unit(legs, p) * units, 2) for p in prices]


if __name__ == "__main__":
    import json

    example = {
        "underlying": "NIFTY",
        "legs": [
            {"action": "buy", "type": "call", "strike": 24000, "premium": 150, "lots": 1},
            {"action": "buy", "type": "put", "strike": 24000, "premium": 140, "lots": 1},
        ],
    }
    print(json.dumps(analyze(example), indent=2))
