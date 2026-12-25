"""Tests for reading typed trades. Run with:  python -m pytest"""

from types import SimpleNamespace

import pytest

import ai_reader
from trade_reader import general_hint, read_nifty_trade, what_is_missing


def leg(action, kind, strike, premium, lots=1):
    return {"action": action, "type": kind, "strike": strike, "premium": premium, "lots": lots}


STRADDLE = [leg("buy", "call", 24000, 150), leg("buy", "put", 24000, 140)]


@pytest.mark.parametrize("text,legs", [
    ("Buy 1 lot 24000 call at 150", [leg("buy", "call", 24000, 150)]),
    ("sold 2 lots of NIFTY 24,000 PE @ ₹140.50", [leg("sell", "put", 24000, 140.5, 2)]),
    ("Buy a 24000 straddle, call 150, put 140", STRADDLE),
    ("buy 24000 straddle put at 140 and call at 150.", STRADDLE),
    ("Buy 24000 call at 150 and 24000 put at 140", STRADDLE),
    ("Sell 2 lots 23800/24200 strangle, call 80, put 70",
     [leg("sell", "call", 24200, 80, 2), leg("sell", "put", 23800, 70, 2)]),
    ("buy 24000 call at 150, sell 24200 call at 60",
     [leg("buy", "call", 24000, 150), leg("sell", "call", 24200, 60)]),
])
def test_reads(text, legs):
    assert read_nifty_trade(text) == {"underlying": "NIFTY", "legs": legs}


@pytest.mark.parametrize("text", [
    "", "hello", "Buy 1 AAPL 200 call for $5", "buy 24000 call",
    "24000 call at 150", "buy 24000 straddle for 290", "buy 200 call at 5",
    "buy banknifty 52000 call at 300", "buy 24000 strangle, call 80, put 70",
    "buy 0 lots 24000 call at 150", "don't buy 24000 call at 150",
])
def test_refuses_instead_of_guessing(text):
    assert read_nifty_trade(text) is None


@pytest.mark.parametrize("text,question,example", [
    ("buy nifty 24000 call", "did you pay?", "Buy NIFTY 24000 call at 150"),
    ("sell 2 lots 24200 put", "did you get?", "Sell 2 lots NIFTY 24200 put at 150"),
    ("24000 call", "buying or selling", "Buy NIFTY 24000 call at 150"),
    ("buy 24000 straddle", "call and put premiums",
     "Buy NIFTY 24000 straddle, call 150, put 140"),
    ("sell 23800/24200 strangle", "call and put premiums",
     "Sell NIFTY 23800/24200 strangle, call 150, put 140"),
])
def test_says_what_is_missing(text, question, example):
    message = what_is_missing(text)
    assert question in message and message.endswith(f"Try: {example}")
    assert read_nifty_trade(example)


def test_asks_buy_or_sell_when_only_that_is_missing():
    assert "Buy or Sell" in what_is_missing("24000 call at 150")


@pytest.mark.parametrize("text", [
    "", "hello", "buy 200 call", "buy 24000 strangle", "buy banknifty 52000 call",
])
def test_gives_no_hint_when_unsure(text):
    assert what_is_missing(text) is None


def fake_claude(problem=None, legs=()):
    details = ai_reader.TradeDetails(problem=problem, legs=list(legs))
    answer = SimpleNamespace(parsed_output=details, stop_reason="end_turn")
    messages = SimpleNamespace(parse=lambda **_: answer)
    return SimpleNamespace(beta=SimpleNamespace(messages=messages))


def test_claudes_answer_becomes_our_format():
    trade = ai_reader.read_with_ai("...", fake_claude(legs=STRADDLE))
    assert trade == {"underlying": "NIFTY", "legs": STRADDLE}


@pytest.mark.parametrize("claude", [
    fake_claude(problem="What premium did you pay?"),
    fake_claude(), fake_claude(legs=[leg("buy", "call", 24000, -5)]),
])
def test_claude_problems_are_explained(claude):
    with pytest.raises(ai_reader.AIReaderError):
        ai_reader.read_with_ai("...", claude)


@pytest.mark.parametrize("text,words", [
    ("buy call at 150", "Which strike"),
    ("buy 24000 straddle for 290", "two premiums"),
    ("buy nifty 24k straddle at 150 and 140", "Which premium"),
    ("buy 2 lots 24000 call at 150 and 24000 put", "premium for each option"),
    ("should I buy this?", "need a NIFTY trade"),
    ("hello", "need a NIFTY trade"),
    ("", "need a NIFTY trade"),
])
def test_general_hint_covers_the_rest(text, words):
    assert read_nifty_trade(text) is None
    assert what_is_missing(text) is None
    assert words in general_hint(text)
