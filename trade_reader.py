"""Reads a typed NIFTY trade without using AI.

Returns the trade in our agreed format, or None if it can't read it.
It understands sentences like these:
    Buy 1 lot 24000 call at 150
    Buy a 24000 straddle, call 150, put 140
    Sell 2 lots 23800/24200 strangle, call 80, put 70
    Sell 24200 call at 80 and 23800 put at 70
"""

import re

LOWEST_STRIKE, HIGHEST_STRIKE = 5_000, 100_000  # catches typing mistakes

NUMBER = r"((?:\d{1,3}(?:,\d{2,3})+|\d+)(?:\.\d+)?)"
START = r"(?:(buy|sell) )?(?:(\d{1,4}) lots?(?: of)? |an? )?(?:nifty )?"
MONEY = r"(?:(?:at|for|@) ?)?(?:₹|rs\.?|inr)? ?" + NUMBER
JOIN = r"(?: ?[,;:+&] ?| and | with )+"

LEG = re.compile(START + NUMBER + r" (call|put) " + MONEY)
PAIR = re.compile(
    START + NUMBER + r"(?: ?(?:/|-|and) ?" + NUMBER + r")? (straddle|strangle)"
    + r"(?:" + JOIN + r"| )(call|put) " + MONEY + JOIN + r"(call|put) " + MONEY
)


def tidy(text):
    """Make different ways of writing the same thing look alike."""
    text = " ".join(text.lower().split()).rstrip(".")
    for pattern, word in [
        (r"\b(bought|buying|long)\b", "buy"), (r"\b(sold|selling|short)\b", "sell"),
        (r"\b(calls|ce)\b", "call"), (r"\b(puts|pe)\b", "put"),
        (r"\b(one|single) lot\b", "1 lot"), (r"^i (?:want to |will )?", ""),
    ]:
        text = re.sub(pattern, word, text)
    return text


def number(text):
    value = float(text.replace(",", ""))
    return int(value) if value.is_integer() else value


def make_leg(action, kind, strike, premium, lots):
    return {"action": action, "type": kind, "strike": number(strike),
            "premium": number(premium), "lots": int(lots or 1)}


def read_pair(match):
    """A straddle or strangle, such as: buy a 24000 straddle, call 150, put 140"""
    action, lots, first, second, name, kind1, price1, kind2, price2 = match.groups()
    if action is None or kind1 == kind2:
        return None
    if (name == "strangle") != (second is not None):
        return None  # a straddle has one strike, a strangle has two
    low, high = sorted([first, second or first], key=number)
    if name == "strangle" and number(low) == number(high):
        return None
    premiums = {kind1: price1, kind2: price2}
    return [make_leg(action, "call", high, premiums["call"], lots),
            make_leg(action, "put", low, premiums["put"], lots)]


def read_legs(text):
    """One or more options, such as: sell 24200 call at 80 and 23800 put at 70"""
    legs, action, lots, position = [], None, None, 0
    while True:
        match = LEG.match(text, position)
        if match is None:
            return None
        new_action, new_lots, strike, kind, premium = match.groups()
        action, lots = new_action or action, new_lots or lots
        if action is None:
            return None
        legs.append(make_leg(action, kind, strike, premium, lots))
        if match.end() == len(text):
            return legs
        join = re.compile(JOIN).match(text, match.end())
        if join is None:
            return None
        position = join.end()


def looks_right(trade):
    """Simple checks that the numbers make sense for NIFTY."""
    return all(
        LOWEST_STRIKE <= leg["strike"] <= HIGHEST_STRIKE
        and 0 < leg["premium"] < leg["strike"]
        and 1 <= leg["lots"] <= 1000
        for leg in trade["legs"]
    )


def read_nifty_trade(text):
    text = tidy(text)
    pair = PAIR.fullmatch(text)
    legs = read_pair(pair) if pair else read_legs(text)
    if not legs:
        return None
    trade = {"underlying": "NIFTY", "legs": legs}
    return trade if looks_right(trade) else None


NO_PRICE = re.compile(START + NUMBER + r" (call|put)")
NO_PRICE_PAIR = re.compile(
    START + NUMBER + r"(?: ?(?:/|-|and) ?" + NUMBER + r")? (straddle|strangle)"
)


def what_is_missing(text):
    """Say what to add if a trade is nearly complete. Returns None if we can't tell."""
    text = tidy(text)
    single, pair = NO_PRICE.fullmatch(text), NO_PRICE_PAIR.fullmatch(text)
    if single:
        action, lots, strike, kind = single.groups()
        name, prices = f"{strike} {kind}", "at 150"
    elif pair:
        action, lots, first, second, kind = pair.groups()
        if (kind == "strangle") != (second is not None):
            return None
        strikes = f"{first}/{second}" if second else first
        name, prices = f"{strikes} {kind}", "call 150, put 140"
    else:
        # Everything is there except the word buy or sell
        if not text.startswith(("buy", "sell")) and read_nifty_trade("buy " + text):
            return "Are you buying or selling? Start with the word Buy or Sell."
        return None

    size = f"{lots} {'lot' if int(lots) == 1 else 'lots'} " if lots else ""
    example = f"{(action or 'buy').capitalize()} {size}NIFTY {name}"
    example += f", {prices}" if pair else f" {prices}"
    if read_nifty_trade(example) is None:
        return None  # something else is wrong too, such as an impossible strike
    if action is None:
        question = "Are you buying or selling, and what's the premium (the price per unit)?"
    elif pair:
        question = "What are the call and put premiums (the prices per unit)?"
    elif action == "sell":
        question = "What premium (price per unit) did you get?"
    else:
        question = "What premium (price per unit) did you pay?"
    return f"{question} Try: {example}"


def general_hint(text):
    """A simpler hint, for when what_is_missing can't tell. May also return None."""
    text = tidy(text)
    options = re.findall(r"\b(?:call|put|straddle|strangle)\b", text)
    if not options:
        return "I need a NIFTY trade to explain. Try: Buy 24000 call at 150"
    if not re.search(r"\b(?:buy|sell)\b", text):
        return "Are you buying or selling? Start with Buy or Sell, like: Buy 24000 call at 150"

    # Sort the numbers: big ones are strikes, small ones are premiums
    text = re.sub(r"\b\d+ lots?\b", "", text)
    text = re.sub(r"\b(\d+)k\b", r"\g<1>000", text)
    numbers = [number(found) for found in re.findall(NUMBER, text)]
    strikes = [n for n in numbers if n >= LOWEST_STRIKE]
    premiums = [n for n in numbers if n < LOWEST_STRIKE]
    if not strikes:
        return "Which strike? NIFTY strikes look like 24000. Try: Buy 24000 call at 150"

    if "straddle" in options or "strangle" in options:
        if len(premiums) < 2:
            return "I need two premiums, one for the call and one for the put, like: call 150, put 140"
        if "call" not in options or "put" not in options:
            return "Which premium is for the call and which is for the put? Write it like: call 150, put 140"
    elif not premiums:
        return "What's the premium (the price per unit)? Add it at the end, like: Buy 24000 call at 150"
    elif len(premiums) < len(options):
        return "I need a premium for each option, like: Buy 24000 call at 150 and 24000 put at 140"
    return None
