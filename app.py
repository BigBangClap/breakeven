import streamlit as st

from trade import read_trade, work_out_numbers


def money(amount):
    """Show 1200 as $1,200 and 5.5 as $5.50."""
    # Keep extra decimals if there are any, so we never round a price wrongly
    decimals = max(2, -amount.normalize().as_tuple().exponent)
    text = f"{amount:,.{decimals}f}".removesuffix(".00")
    # The backslash stops Streamlit from treating $ as a math symbol
    return rf"\${text}"


# The big heading at the top of the page
st.title("Breakeven")

# A box the user can type in; whatever they type is saved in "text"
text = st.text_area(
    "Describe your trade", placeholder="Buy 1 AAPL 200 call for $5"
)
st.caption(r"Use the price per share: \$5 means \$500 for one contract.")

if st.button("Explain my trade"):
    trade = read_trade(text)

    if trade is None:
        st.warning(
            "I couldn't read that trade. For now I only understand buying one "
            r"kind of call or put, written like: Buy 1 AAPL 200 call for \$5"
        )
    elif trade["kind"] == "put" and trade["price"] >= trade["strike"]:
        st.warning(
            "That put costs as much as its strike price or more, so it could "
            "never make money. Please check the numbers."
        )
    else:
        numbers = work_out_numbers(trade)
        ticker = trade["ticker"]
        strike = money(trade["strike"])
        cost = money(numbers["cost"])
        breakeven = money(numbers["breakeven"])

        if trade["kind"] == "call":
            action = "buy"
            side = "above"
            best_case = "there's no limit, because the stock can keep rising."
        else:
            action = "sell"
            side = "below"
            best_case = f"{money(numbers['max_profit'])}, if {ticker} falls to \\$0."

        st.markdown(
            f"""
- **What it means:** you're paying for the right to {action} {numbers['shares']:,} shares of {ticker} at {strike} each.
- **Cost:** {cost}, which is also the most you can lose on the option.
- **Breakeven:** {ticker} needs to be at {breakeven} when the option expires for you to get your money back. You make money {side} that price.
- **Most you can make:** {best_case}
"""
        )
        st.caption(
            "These numbers are for holding until the option expires, and leave "
            "out broker fees. This is an explanation, not financial advice."
        )
