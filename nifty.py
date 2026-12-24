"""The NIFTY page: pick a strategy, and see its numbers, chart and risk.

All the math comes from payoff_engine.py. This file only asks and shows.
"""

import altair as alt
import pandas as pd
import streamlit as st

from chart import BLUE, GRAY, GREEN, RED
from payoff_engine import NIFTY_LOT_SIZE, UNLIMITED, analyze, payoff_curve

STRATEGIES = {
    "Call": "One call. The buyer gains when NIFTY rises.",
    "Put": "One put. The buyer gains when NIFTY falls.",
    "Straddle": "A call and a put at the same strike. The buyer gains from a big "
    "move either way.",
    "Strangle": "A call at a higher strike and a put at a lower strike. It's cheaper "
    "than a straddle, but NIFTY must move further.",
}


def rupees(amount):
    """Show 18850 as ₹18,850 and -9.5 as -₹9.50."""
    if amount == UNLIMITED:
        return "No limit"
    text = f"{abs(amount):,.2f}".removesuffix(".00")
    return f"-₹{text}" if amount < 0 else f"₹{text}"


def points(price):
    """Show a NIFTY level, such as 23,710 or 23,119.25."""
    return f"{price:,.2f}".removesuffix(".00")


def ask_strategy():
    """Ask the questions. Returns the trade in our agreed format, or None."""
    left, right = st.columns(2)
    name = left.selectbox("Which strategy?", list(STRATEGIES), index=2, key="nifty_name")
    action = right.segmented_control(
        "Are you buying or selling it?", ["Buy", "Sell"], default="Buy", key="nifty_action"
    )
    st.caption(f"{STRATEGIES[name]} The starting numbers are made up.")

    has_call, has_put = name != "Put", name != "Call"

    def ask_strike(label, value, key):
        return st.number_input(
            label, min_value=50, max_value=200_000, value=value, step=50, key=key,
            help="The NIFTY level fixed in the contract.",
        )

    def ask_premium(label, value, key):
        return st.number_input(
            label, min_value=0.05, max_value=50_000.0, value=value, step=5.0, key=key,
            help="The option's price per unit, as shown in a broker app.",
        )

    legs = {}
    if name == "Straddle":
        strike = ask_strike("Strike price (same for both)", 24000, "nifty_strike")
        legs = {"call": [strike], "put": [strike]}
    columns = st.columns(2 if has_call and has_put else 1)
    if has_call:
        with columns[0]:
            if name != "Straddle":
                start = 24200 if name == "Strangle" else 24000
                legs["call"] = [ask_strike("Call strike", start, f"nifty_call_strike_{name}")]
            legs["call"].append(ask_premium("Call premium (₹)", 150.0, "nifty_call_premium"))
    if has_put:
        with columns[-1]:
            if name != "Straddle":
                start = 23800 if name == "Strangle" else 24000
                legs["put"] = [ask_strike("Put strike", start, f"nifty_put_strike_{name}")]
            legs["put"].append(ask_premium("Put premium (₹)", 140.0, "nifty_put_premium"))

    lots = st.number_input(
        "How many lots?", min_value=1, max_value=1000, value=1, key="nifty_lots",
        help=f"This app uses {NIFTY_LOT_SIZE} units per NIFTY lot.",
    )

    if action is None:
        st.info("Choose **Buy** or **Sell** to see the result.")
        return None
    if name == "Strangle" and legs["call"][0] <= legs["put"][0]:
        st.warning("In a strangle, the call strike must be higher than the put strike.")
        return None
    if has_put and legs["put"][1] >= legs["put"][0]:
        st.warning("The put costs as much as its strike or more. Please check the numbers.")
        return None

    return {
        "underlying": "NIFTY",
        "legs": [
            {"action": action.lower(), "type": kind, "strike": strike,
             "premium": premium, "lots": lots}
            for kind, (strike, premium) in legs.items()
        ],
    }


def nifty_chart(trade, breakevens):
    """The profit/loss line, in the same colors as the stock chart."""
    prices, profits = payoff_curve(trade)
    data = pd.DataFrame({"nifty": prices, "profit": profits})
    data["gain"] = data["profit"].clip(lower=0)
    data["loss"] = data["profit"].clip(upper=0)
    data["At"] = [points(p) for p in prices]
    data["Result"] = [rupees(p) for p in profits]

    x = alt.X("nifty:Q", title="NIFTY at expiry", scale=alt.Scale(zero=False, nice=False),
              axis=alt.Axis(format=",.0f", grid=False, tickCount=6))
    axis = alt.Axis(
        tickCount=6,
        labelExpr="(datum.value < 0 ? '-₹' : '₹') + format(abs(datum.value), ',')",
    )

    def y(column):
        return alt.Y(f"{column}:Q", title="Profit or loss", axis=axis)

    base = alt.Chart(data).encode(x=x)
    marks = pd.DataFrame({"nifty": breakevens, "label": [points(b) for b in breakevens]})
    even = alt.Chart(marks).encode(x="nifty:Q")
    hover = alt.selection_point(nearest=True, on="pointerover", fields=["nifty"], empty=False)

    return alt.layer(
        base.mark_area(color=GREEN, opacity=0.28).encode(y=y("gain")),
        base.mark_area(color=RED, opacity=0.28).encode(y=y("loss")),
        alt.Chart(pd.DataFrame({"profit": [0]})).mark_rule(color=GRAY).encode(y="profit:Q"),
        even.mark_rule(color=GRAY, strokeWidth=1.5, strokeDash=[6, 4]),
        even.mark_text(color=GRAY, baseline="bottom", dy=-4, fontSize=13).encode(
            y=alt.value(0), text="label:N"),
        base.mark_line(color=BLUE, strokeWidth=2).encode(y=y("profit")),
        base.mark_circle(color=BLUE, size=80).encode(
            y=y("profit"),
            tooltip=[alt.Tooltip("At:N", title="NIFTY"),
                     alt.Tooltip("Result:N", title="Profit or loss")],
            opacity=alt.condition(hover, alt.value(1), alt.value(0)),
        ).add_params(hover),
    ).properties(background="transparent", height=340,
                 padding={"top": 24, "left": 5, "right": 15, "bottom": 5})


def explain_risk(trade, result):
    """A few plain sentences about what can go wrong."""
    legs = trade["legs"]
    kinds = {leg["type"] for leg in legs}
    best, worst = (rupees(result["position"][key]) for key in ("max_profit", "max_loss"))
    evens = [f"**{points(b)}**" for b in result["breakevens"]]

    if len(kinds) == 2:
        outside = f"below {evens[0]} or above {evens[1]}"
        inside = f"between {evens[0]} and {evens[1]}"
    elif "call" in kinds:
        outside, inside = f"above {evens[0]}", f"below {evens[0]}"
    else:
        outside, inside = f"below {evens[0]}", f"above {evens[0]}"

    if legs[0]["action"] == "buy":
        st.markdown(
            f"- You make money if NIFTY ends {outside}.\n"
            f"- You lose money if it ends {inside}.\n"
            f"- The most you can lose is the **{worst}** you pay at the start."
        )
        return
    st.markdown(
        f"- You are paid **{best}** at the start. That's the most you can make.\n"
        f"- You keep some or all of it if NIFTY ends {inside}.\n"
        f"- You lose money if it ends {outside}."
    )
    if worst == "No limit":
        st.error("**Your loss has no limit.** NIFTY can keep rising, and so can your loss.")
    else:
        st.error(f"**You could lose up to {worst}**, if NIFTY fell all the way to 0.")


def show_nifty():
    """The whole NIFTY page."""
    trade = ask_strategy()
    if trade is None:
        return
    result = analyze(trade)
    evens = " and ".join(points(b) for b in result["breakevens"])

    with st.container(key="summary"):
        left, right = st.columns(2)
        left.metric("Most you can lose", rupees(result["position"]["max_loss"]), border=True)
        right.metric("Most you can make", rupees(result["position"]["max_profit"]), border=True)
        st.metric("Breakeven" if len(result["breakevens"]) == 1 else "Breakevens",
                  evens, border=True)
    unit = result["per_unit"]
    st.caption(
        f"For {result['total_units']:,} units (lots × {result['lot_size']}). "
        f"Per unit: max loss {rupees(unit['max_loss']).lower()}, "
        f"max profit {rupees(unit['max_profit']).lower()}."
    )

    with st.container(key="graph"):
        st.markdown("**Your profit or loss at expiry** (dashed lines are breakevens)")
        st.altair_chart(nifty_chart(trade, result["breakevens"]),
                        alt=f"Profit or loss at expiry, crossing zero at {evens}")

    st.subheader("What's the risk?", divider="violet")
    explain_risk(trade, result)
    st.caption(
        "This is the result at expiry only. It leaves out brokerage and taxes. "
        "This is an explanation, not financial advice."
    )
