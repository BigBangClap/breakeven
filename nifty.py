"""Asks for a NIFTY trade, and shows its numbers, chart, risk and sums.

All the math comes from payoff_engine.py. This file only asks and shows.
"""

import altair as alt
import pandas as pd
import streamlit as st

from payoff_engine import (
    NIFTY_LOT_SIZE,
    UNLIMITED,
    analyze,
    leg_profit,
    payoff_curve,
    profit_per_unit,
)

BLUE, GRAY, GREEN, RED = "#338ced", "#a3a1b8", "#0aac23", "#dc3c3d"

STRATEGIES = {
    "Call": "One call. The buyer gains when NIFTY rises.",
    "Put": "One put. The buyer gains when NIFTY falls.",
    "Straddle": "A call and a put at the same strike. The buyer gains from a big "
    "move either way.",
    "Strangle": "A call at a higher strike and a put at a lower strike. It's cheaper "
    "than a straddle, but NIFTY must move further.",
}


def option(action, kind, strike, premium):
    return {"action": action, "type": kind, "strike": strike, "premium": premium, "lots": 1}


EXAMPLES = {
    ":material/trending_up: NIFTY will go up": [option("buy", "call", 24000, 150)],
    ":material/trending_down: NIFTY will go down": [option("buy", "put", 24000, 140)],
    ":material/swap_vert: A big move, either way": [
        option("buy", "call", 24000, 150), option("buy", "put", 24000, 140)],
    ":material/trending_flat: Not much will happen": [
        option("sell", "call", 24200, 80), option("sell", "put", 23800, 70)],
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


def describe(trade):
    """Say the trade in words, such as: Buy 1 lot 24,000 call at ₹150"""
    return " + ".join(
        f"{leg['action'].capitalize()} {leg['lots']} {'lot' if leg['lots'] == 1 else 'lots'} "
        f"{points(leg['strike'])} {leg['type']} at {rupees(leg['premium'])}"
        for leg in trade["legs"]
    )


def choose_example():
    """Let the person pick an example. Returns the trade, or None."""
    st.markdown("**What do you think NIFTY will do?** The numbers are made up.")
    choice = st.segmented_control(
        "Examples", list(EXAMPLES), label_visibility="collapsed", key="example"
    )
    if choice is None:
        return None
    trade = {"underlying": "NIFTY", "legs": EXAMPLES[choice]}
    st.markdown(f"One trade for that view: **{describe(trade)}**")
    return trade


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
            label, min_value=5_000, max_value=100_000, value=value, step=50, key=key,
            help="The NIFTY level fixed in the contract.",
        )

    def ask_premium(label, value, key):
        return st.number_input(
            label, min_value=0.05, max_value=4_999.0, value=value, step=5.0, key=key,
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


def explain_legs(trade):
    """What each option in the trade means."""
    for leg in trade["legs"]:
        strike, price = points(leg["strike"]), rupees(leg["premium"])
        side = "above" if leg["type"] == "call" else "below"
        if leg["action"] == "buy":
            text = f"You pay {price} per unit. It pays you if NIFTY ends {side} {strike}."
        else:
            text = (f"You are paid {price} per unit. You must pay the buyer if NIFTY "
                    f"ends {side} {strike}.")
        st.markdown(f"- **{leg['action'].capitalize()} the {strike} {leg['type']}:** {text}")
    with st.expander("What do these words mean?"):
        st.markdown(
            "- **Call:** gains value when NIFTY rises.\n"
            "- **Put:** gains value when NIFTY falls.\n"
            "- **Strike:** the NIFTY level fixed in the contract.\n"
            "- **Premium:** the price of the option. The seller keeps it whatever happens.\n"
            "- **Expiry:** the day the contract ends.\n"
            f"- **Lot:** options trade in bundles. This app uses {NIFTY_LOT_SIZE} units per lot.\n"
            "- **Breakeven:** the NIFTY level where you neither make nor lose money."
        )


def find_zones(trade, breakevens):
    """Split NIFTY into zones at the breakevens. Returns (where you gain, where you lose)."""
    evens = [f"**{points(b)}**" for b in breakevens]
    edges = [0, *breakevens, (breakevens or [0])[-1] + 200_000]
    gains, losses = [], []
    for i in range(len(edges) - 1):
        if not breakevens:
            words = "anywhere"
        elif i == 0:
            words = f"below {evens[0]}"
        elif i == len(breakevens):
            words = f"above {evens[-1]}"
        else:
            words = f"between {evens[i - 1]} and {evens[i]}"
        profit = profit_per_unit(trade["legs"], (edges[i] + edges[i + 1]) / 2)
        if profit > 0:
            gains.append(words)
        elif profit < 0:
            losses.append(words)
    return gains, losses


def explain_risk(trade, result):
    """A few plain sentences about what can go wrong."""
    gains, losses = find_zones(trade, result["breakevens"])
    worst = result["position"]["max_loss"]
    lines = []
    if gains:
        lines.append(f"- You make money if NIFTY ends {' or '.join(gains)}.")
    if losses:
        lines.append(f"- You lose money if it ends {' or '.join(losses)}.")

    if all(leg["action"] == "buy" for leg in trade["legs"]):
        lines.append(f"- The most you can lose is the **{rupees(worst)}** you pay at the start.")
    elif all(leg["action"] == "sell" for leg in trade["legs"]):
        best = rupees(result["position"]["max_profit"])
        lines.append(f"- You are paid **{best}** at the start. That's the most you can make.")
    st.markdown("\n".join(lines))

    if worst == UNLIMITED:
        st.error("**Your loss has no limit.** NIFTY can keep rising, and so can your loss.")
    elif any(leg["action"] == "sell" for leg in trade["legs"]):
        # Only mention 0 if the loss is still growing below the lowest strike
        lowest = min(leg["strike"] for leg in trade["legs"])
        still_growing = profit_per_unit(trade["legs"], 0) < profit_per_unit(trade["legs"], lowest)
        at_zero = round(-profit_per_unit(trade["legs"], 0) * result["total_units"], 2)
        ending = ", if NIFTY fell all the way to 0" if still_growing and at_zero == worst else ""
        st.error(f"**You could lose up to {rupees(worst)}**{ending}.")


def pick_endings(trade, breakevens):
    """A low, a middle and a high NIFTY level to show the sums for."""
    strikes = [leg["strike"] for leg in trade["legs"]]
    important = strikes + breakevens
    if len(strikes) == 1 and breakevens:
        middle = breakevens[0]
    else:
        middle = round((min(strikes) + max(strikes)) / 2)
    low = max(0, int(min(important) - 200) // 50 * 50)
    high = -(-int(max(important) + 200) // 50) * 50
    return [low, middle, high]


def tell_ending(start, end, total):
    """Say one ending in words. Minus amounts are money the person pays."""
    if start < 0:
        first = f"You paid {rupees(-start)} at the start."
    elif start > 0:
        first = f"You were paid {rupees(start)} at the start."
    else:
        first = "At the start, the money in and out cancels out."
    if end > 0:
        second = f"At the end, you get {rupees(end)}."
    elif end < 0:
        second = f"At the end, you must pay {rupees(-end)}."
    else:
        second = "At the end, no money changes hands."
    if total > 0:
        third = f"So you've **made {rupees(total)}**."
    elif total < 0:
        third = f"So you've **lost {rupees(-total)}**."
    else:
        third = "So you **break even**."
    return f"{first} {second} {third}"


def show_endings(trade, result):
    """Three possible endings in words, with the sums tucked away."""
    for letter, level in zip("ABC", pick_endings(trade, result["breakevens"])):
        total = start = 0
        sums = []
        for leg in trade["legs"]:
            per_unit = leg_profit(leg, level)
            units = leg["lots"] * result["lot_size"]
            total += per_unit * units
            sign = 1 if leg["action"] == "buy" else -1
            pays = per_unit + sign * leg["premium"]
            start -= sign * leg["premium"] * units
            # A buyer gets the payout minus the premium. A seller is the other way round.
            first, second = (pays, leg["premium"]) if sign == 1 else (leg["premium"], -pays)
            sums.append(
                f"- **{leg['action'].capitalize()} {points(leg['strike'])} {leg['type']}:** "
                f"({rupees(round(first, 2))} − {rupees(round(second, 2))}) × {units:,} units "
                f"= **{rupees(round(per_unit * units, 2))}**"
            )
        total, start = round(total, 2), round(start, 2)
        if total > 0:
            badge = f":green-badge[Profit: {rupees(total)}]"
        elif total < 0:
            badge = f":red-badge[Loss: {rupees(-total)}]"
        else:
            badge = ":gray-badge[Break even: ₹0]"
        with st.container(border=True, key=f"scenario_{letter}"):
            st.markdown(f"**NIFTY ends at {points(level)}** {badge}")
            st.markdown(tell_ending(start, round(total - start, 2), total))
            with st.expander("Show me the math", icon=":material/calculate:",
                             key=f"math_{letter}"):
                if len(sums) > 1:
                    sums.append(f"- **Add them up:** {rupees(total)}")
                st.markdown("\n".join(sums))
                notes = []
                if any(leg["action"] == "buy" for leg in trade["legs"]):
                    notes.append("**Buy:** what the option pays you, minus the premium you paid.")
                if any(leg["action"] == "sell" for leg in trade["legs"]):
                    notes.append("**Sell:** the premium you got, minus what you must pay.")
                st.caption(" ".join(notes) + " A minus sign in the answer means a loss.")


def show_trade(trade):
    """Everything about one trade, from the big numbers to the small sums."""
    result = analyze(trade)
    evens = " and ".join(points(b) for b in result["breakevens"]) or "None"

    with st.container(key="summary"):
        left, right = st.columns(2)
        left.metric("Most you can lose", rupees(result["position"]["max_loss"]), border=True)
        right.metric("Most you can make", rupees(result["position"]["max_profit"]), border=True)
        st.metric("Breakeven" if len(result["breakevens"]) == 1 else "Breakevens",
                  evens, border=True)
    unit = result["per_unit"]
    st.caption(
        f"1 lot = {result['lot_size']} units. "
        f"Per unit: max loss {rupees(unit['max_loss']).lower()}, "
        f"max profit {rupees(unit['max_profit']).lower()}."
    )

    with st.container(key="graph"):
        st.markdown("**Your profit or loss at expiry** (dashed lines are breakevens)")
        st.altair_chart(nifty_chart(trade, result["breakevens"]),
                        alt=f"Profit or loss at expiry, crossing zero at {evens}")

    st.subheader("What's the risk?", divider="violet")
    explain_risk(trade, result)
    st.subheader("What does this trade mean?", divider="blue")
    explain_legs(trade)
    st.subheader("Three possible endings", divider="violet")
    show_endings(trade, result)
    st.caption(
        "This is the result at expiry only. It leaves out brokerage and taxes. "
        "This is an explanation, not financial advice."
    )
