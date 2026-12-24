"""Helps people who are new to trading: ready-made examples and easy questions."""

import streamlit as st

from trade import read_trade

EXAMPLES = {
    ":material/trending_up: I think a stock will go up": "Buy 1 AAPL 200 call for $5",
    ":material/trending_down: I think a stock will go down": "Buy 1 AAPL 200 put for $5",
}

# A few well-known companies, so nobody has to know the short symbols
COMPANIES = {
    "Apple (AAPL)": "AAPL",
    "Amazon (AMZN)": "AMZN",
    "Google (GOOGL)": "GOOGL",
    "Microsoft (MSFT)": "MSFT",
    "Nvidia (NVDA)": "NVDA",
    "Tesla (TSLA)": "TSLA",
}


def choose_example():
    """Let the person pick an example. Returns the trade, or None."""
    st.markdown("**Pick the one you're curious about.** The numbers are made up.")
    choice = st.segmented_control(
        "Examples", list(EXAMPLES), label_visibility="collapsed", key="example"
    )
    return read_trade(EXAMPLES[choice]) if choice else None


def build_trade():
    """Ask simple questions. Returns the trade, or None if something is missing."""
    st.markdown(
        "**Change any answer and watch the explanation below change.** "
        "It starts with made-up numbers, and nothing here buys anything."
    )

    company = st.selectbox(
        "Which company?",
        list(COMPANIES),
        accept_new_options=True,
        help="Not in the list? Type its short stock symbol, such as KO for Coca-Cola.",
        key="company",
    )
    direction = st.segmented_control(
        "Do you think its stock price will go up or down?",
        ["Up", "Down"],
        default="Up",
        format_func=lambda way: f":material/trending_{way.lower()}: {way}",
        key="direction",
    )

    kind = "put" if direction == "Down" else "call"
    right = "sell" if kind == "put" else "buy"
    left, middle, last = st.columns(3, vertical_alignment="bottom")
    strike = left.number_input(
        f"What price do you want to be able to {right} at? ($)",
        min_value=0.5,
        max_value=100_000.0,
        value=200.0,
        step=1.0,
        help="Traders call this the strike price. Your broker app lists the "
        "ones you can choose. It's often close to today's stock price.",
        key="strike",
    )
    price = middle.number_input(
        "What does the option cost per share? ($)",
        min_value=0.01,
        max_value=100_000.0,
        value=5.0,
        step=0.5,
        help="Your broker app shows this next to each strike price. One "
        "contract covers 100 shares, so 5 here means 500 dollars.",
        key="price",
    )
    contracts = last.number_input(
        "How many contracts?",
        min_value=1,
        max_value=1000,
        value=1,
        help="Each contract covers 100 shares. Beginners usually look at 1.",
        key="contracts",
    )

    if direction is None:
        st.info("Choose **Up** or **Down** to see the explanation.")
        return None

    symbol = COMPANIES.get(company, company or "")
    trade = read_trade(f"Buy {contracts} {symbol} {strike:.2f} {kind} for ${price:.2f}")
    if trade is None:
        st.warning(
            "Please choose a company, or type its short stock symbol, such as KO."
        )
        return None

    belief = "go down" if kind == "put" else "go up"
    st.markdown(
        f"You think the price will {belief}, so this is called **buying a {kind}**."
    )
    return trade
