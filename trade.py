"""Reads a simple options trade and works out its key numbers."""

import re
from decimal import Decimal

# One options contract normally covers 100 shares
SHARES_PER_CONTRACT = 100

# A number such as 5, 5.25, .50 or 1,200
NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+"

# The sentence we understand: Buy 1 AAPL 200 call for $5
TRADE_PATTERN = re.compile(
    r"(?:buy|bought)\s+"
    r"(?:(?P<contracts>\d+|an?)\s+)?"
    r"(?P<ticker>[a-z]{1,5}(?:\.[a-z])?)\s+"
    rf"\$?(?P<strike>{NUMBER})\s+"
    r"(?P<kind>call|put)s?\s+"
    rf"(?:for|at|@)\s*\$?(?P<price>{NUMBER})"
    r"(?:\s+(?:each|per share|a share))?\.?",
    re.IGNORECASE | re.ASCII,
)


def read_trade(text):
    """Turn the sentence into a dictionary, or return None if we can't read it."""
    match = TRADE_PATTERN.fullmatch(" ".join(text.split()))
    if match is None:
        return None

    contracts = match["contracts"]
    if contracts is None or contracts.lower() in ("a", "an"):
        contracts = 1

    trade = {
        "contracts": int(contracts),
        "ticker": match["ticker"].upper(),
        "strike": Decimal(match["strike"].replace(",", "")),
        "kind": match["kind"].lower(),
        "price": Decimal(match["price"].replace(",", "")),
    }
    if trade["contracts"] == 0 or trade["strike"] == 0 or trade["price"] == 0:
        return None
    return trade


def work_out_numbers(trade):
    """Work out cost, breakeven and best case if held until it expires."""
    shares = trade["contracts"] * SHARES_PER_CONTRACT
    cost = trade["price"] * shares

    if trade["kind"] == "call":
        breakeven = trade["strike"] + trade["price"]
        max_profit = None  # no limit: a stock can keep rising
    else:
        breakeven = trade["strike"] - trade["price"]
        max_profit = breakeven * shares  # best case: the stock falls to $0

    return {
        "shares": shares,
        "cost": cost,
        "breakeven": breakeven,
        "max_profit": max_profit,
    }
