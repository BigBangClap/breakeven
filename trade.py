"""Reads a simple options trade and works out its key numbers."""

import re
from decimal import Decimal

# One options contract normally covers 100 shares
SHARES_PER_CONTRACT = 100

# A number such as 5, 5.25, .50 or 1,200
NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+"

# The sentence we understand: Buy 1 AAPL 200 call for $5
TRADE_PATTERN = re.compile(
    r"(?P<action>buy|bought|sell|sold)\s+"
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
        "action": "buy" if match["action"].lower() in ("buy", "bought") else "sell",
        "contracts": int(contracts),
        "ticker": match["ticker"].upper(),
        "strike": Decimal(match["strike"].replace(",", "")),
        "kind": match["kind"].lower(),
        "price": Decimal(match["price"].replace(",", "")),
    }
    if trade["contracts"] == 0 or trade["strike"] == 0 or trade["price"] == 0:
        return None
    return trade


def profit_at(trade, stock_price):
    """Profit (or loss, if negative) if the stock is at this price at expiration."""
    if trade["kind"] == "call":
        option_value = max(stock_price - trade["strike"], Decimal(0))
    else:
        option_value = max(trade["strike"] - stock_price, Decimal(0))

    shares = trade["contracts"] * SHARES_PER_CONTRACT
    buyer_profit = (option_value - trade["price"]) * shares

    # Whatever the buyer makes, the seller loses, and the other way round
    return buyer_profit if trade["action"] == "buy" else -buyer_profit


def work_out_numbers(trade):
    """Work out the key numbers if the trade is held until it expires.

    max_profit or max_loss is None when there is no limit.
    """
    shares = trade["contracts"] * SHARES_PER_CONTRACT
    premium = trade["price"] * shares  # paid by the buyer, received by the seller

    if trade["kind"] == "call":
        breakeven = trade["strike"] + trade["price"]
        buyer_best = None  # no limit: a stock can keep rising
    else:
        breakeven = trade["strike"] - trade["price"]
        buyer_best = breakeven * shares  # best case: the stock falls to $0

    buying = trade["action"] == "buy"
    return {
        "shares": shares,
        "premium": premium,
        "breakeven": breakeven,
        "max_profit": buyer_best if buying else premium,
        "max_loss": premium if buying else buyer_best,
    }
