"""Shows the step-by-step explanation of a trade on the page."""

import streamlit as st

from chart import profit_chart
from trade import SHARES_PER_CONTRACT, profit_at, work_out_numbers


def safe(text):
    """Stop Streamlit from treating $ as a math symbol."""
    return text.replace("$", r"\$")


def money(amount):
    """Show 1200 as $1,200, 5.5 as $5.50 and -500 as -$500."""
    # Keep extra decimals if there are any, so we never round a price wrongly
    decimals = max(2, -amount.normalize().as_tuple().exponent)
    text = f"{abs(amount):,.{decimals}f}".removesuffix(".00")
    return f"-${text}" if amount < 0 else f"${text}"


def write(text):
    st.markdown(safe(text))


def show_math(text, answer=None):
    """Show a sum in math style, with a box around the answer if there is one."""
    if answer is not None:
        text += rf" = \boxed{{{answer}}}"
    st.latex(text.replace("$", r"\$").replace(",", "{,}"))


def pick_scenarios(trade, breakeven):
    """Pick a good, an even and a bad stock price for the end date."""
    strike, price = trade["strike"], trade["price"]
    if trade["kind"] == "call":
        above = breakeven + price * 3
        below = strike - price * 2
        if below <= 0:
            below = strike / 2
        prices = [above, breakeven, below]
    else:
        below = breakeven - price * 3
        if below <= 0:
            below = breakeven / 2
        prices = [below, breakeven, strike + price * 2]
    # What is good for the buyer is bad for the seller
    return prices if trade["action"] == "buy" else prices[::-1]


def show_meaning(trade, numbers):
    """Section 1: what each part of the trade means."""
    buying = trade["action"] == "buy"
    count, ticker = trade["contracts"], trade["ticker"]
    strike, price = money(trade["strike"]), money(trade["price"])
    premium = money(numbers["premium"])
    contracts = "contract" if count == 1 else "contracts"
    kind = trade["kind"] if count == 1 else trade["kind"] + "s"
    right = "buy" if trade["kind"] == "call" else "sell"

    if buying:
        action_text = "You are paying for the option."
        kind_text = f"You have the right to {right} {ticker} shares at {strike} each."
        price_text = f"The option costs {price} per share."
        payment = "So your actual payment is:"
        premium_text = (
            f"That {premium} is called the **premium**. You pay it to get the "
            f"right to {right} the shares at {strike}."
        )
    else:
        duty = "sell" if trade["kind"] == "call" else "buy"
        action_text = "You are being paid to give someone else the option."
        kind_text = (
            f"The buyer gets the right to {right} {ticker} shares at {strike} each. "
            f"If they use it, you must {duty} the shares at that price."
        )
        price_text = f"You are paid {price} per share."
        payment = "So the amount you receive is:"
        premium_text = (
            f"That {premium} is called the **premium**. You keep it no matter what, "
            f"but in return you must {duty} the shares at {strike} if the buyer asks."
        )

    sentence = (
        f"{trade['action'].capitalize()} {count} {ticker} "
        f"{strike[1:]} {kind} for {price}"
    )
    st.subheader(safe(f"1. What does “{sentence}” mean?"), divider="violet")
    write(f"""
| Part | Meaning |
|---|---|
| **{trade['action'].capitalize()}** | {action_text} |
| **{count}** | You are {trade['action']}ing {count} options {contracts}. |
| **{ticker}** | The company's stock symbol. |
| **{strike[1:]} {kind}** | {kind_text} |
| **{price}** | {price_text} |
""")
    write(f"One contract normally covers {SHARES_PER_CONTRACT} shares. {payment}")
    times = f" \\times {count:,}" if count > 1 else ""
    show_math(f"{price} \\times {SHARES_PER_CONTRACT}{times}", premium)
    write(premium_text)


def show_used_math(trade, numbers, stock_price):
    """The sums for when the option gets used."""
    buying, is_call = trade["action"] == "buy", trade["kind"] == "call"
    shares, premium = numbers["shares"], numbers["premium"]
    strike = trade["strike"]
    at_strike, at_market = shares * strike, shares * stock_price
    gap = abs(at_market - at_strike)
    result = profit_at(trade, stock_price)
    now, fixed = money(stock_price), money(strike)

    strike_sum = f"{shares:,} \\times {fixed} = {money(at_strike)}"
    market_sum = f"{shares:,} \\times {now} = {money(at_market)}"

    if buying and is_call:
        write(f"The market price is now {now}, but your contract lets you buy at {fixed}.")
        steps = [
            (f"You buy {shares:,} shares with your contract:", strike_sum),
            ("Those shares are worth:", market_sum),
        ]
    elif buying:
        write(f"The market price is now {now}, but your contract lets you sell at {fixed}.")
        steps = [
            (f"You buy {shares:,} shares at the market price:", market_sum),
            ("You use your contract to sell them for:", strike_sum),
        ]
    elif is_call:
        write(f"The buyer uses the option, so you must sell them shares at {fixed}.")
        steps = [
            (f"You don't own any, so you buy {shares:,} at the market price:", market_sum),
            ("The buyer only pays you:", strike_sum),
        ]
    else:
        write(f"The buyer uses the option, so you must buy their shares at {fixed}.")
        steps = [
            (f"You pay for {shares:,} shares:", strike_sum),
            ("But those shares are only worth:", market_sum),
        ]

    for words, math in steps:
        write(words)
        show_math(math)

    bigger, smaller = max(at_strike, at_market), min(at_strike, at_market)
    write("The difference is:")
    show_math(f"{money(bigger)} - {money(smaller)} = {money(gap)}")
    if buying:
        write(f"But remember, you paid {money(premium)} for the option:")
        show_math(f"{money(gap)} - {money(premium)}", money(result))
    else:
        write(f"You lose that, but you keep the {money(premium)} you were paid:")
        show_math(f"{money(premium)} - {money(gap)}", money(result))


def show_scenario(letter, trade, numbers, stock_price):
    """One possible ending, in its own box."""
    ticker, strike = trade["ticker"], trade["strike"]
    premium, now = money(numbers["premium"]), money(stock_price)
    result = profit_at(trade, stock_price)
    is_call = trade["kind"] == "call"
    used = stock_price > strike if is_call else stock_price < strike

    if result > 0:
        face, badge = "😀", f":green-badge[Profit: {money(result)}]"
    elif result < 0:
        face, badge = "😟", f":red-badge[Loss: {money(-result)}]"
    else:
        face, badge = "😐", ":gray-badge[Profit: $0]"

    direction = "rises" if stock_price > strike else "falls"
    with st.container(border=True, key=f"scenario_{letter}"):
        write(f"{face} **Scenario {letter}: {ticker} {direction} to {now}** {badge}")

        if used:
            show_used_math(trade, numbers, stock_price)
            if result == 0:
                write("You break even. You haven't made or lost money.")
            return

        fixed = money(strike)
        if trade["action"] == "buy":
            question = (
                f"Why would you buy {ticker} for {fixed} when everyone else can "
                f"buy it for {now}?"
                if is_call
                else f"Why would you sell {ticker} for {fixed} when everyone else "
                f"will pay you {now}?"
            )
            write(
                f"{question} You wouldn't, so you simply don't use your option.\n\n"
                f"It ends up worth nothing, and you lose the {premium} you paid. "
                "**That's the most you can lose.**"
            )
        else:
            better = "buy for less" if is_call else "sell for more"
            write(
                f"The buyer can {better} in the market, so they don't use the "
                f"option.\n\nYou don't have to do anything, and you keep the "
                f"{premium}. **That's the most you can make.**"
            )


def show_scenarios(trade, numbers):
    """Section 2: three things that could happen."""
    ticker, strike = trade["ticker"], money(trade["strike"])
    shares = f"{numbers['shares']:,}"
    right = "buy" if trade["kind"] == "call" else "sell"
    owner = "You have" if trade["action"] == "buy" else "The buyer has"

    st.subheader("2. What could happen on the end date?", divider="blue")
    write(
        f"Every option has an end date, called its **expiration**. Suppose {ticker} "
        f"is trading at {strike} today. {owner} a contract that says:"
    )
    write(
        f"> “You can {right} {shares} {ticker} shares for {strike} each, "
        "no matter what the market price is.”"
    )
    write("Here are three possible endings:")
    prices = pick_scenarios(trade, numbers["breakeven"])
    for letter, stock_price in zip("ABC", prices):
        show_scenario(letter, trade, numbers, stock_price)


def show_breakeven(trade, numbers):
    """Section 3: the breakeven price and the chart."""
    ticker, breakeven = trade["ticker"], numbers["breakeven"]
    strike, price, even = money(trade["strike"]), money(trade["price"]), money(breakeven)
    buying, is_call = trade["action"] == "buy", trade["kind"] == "call"
    win, lose = ("above", "below") if buying == is_call else ("below", "above")
    low, high = (strike, even) if is_call else (even, strike)

    st.subheader(safe(f"3. The most important number: {even}"), divider="violet")
    write(f"""
- {ticker} **{win}** {even}: you make money.
- {ticker} **at** {even}: you break even.
- {ticker} **{lose}** {even}: you lose money.
""")
    write(f"That {even} is called your **breakeven price**.")
    sign = "+" if is_call else "-"
    show_math(
        rf"\text{{Breakeven}} = \text{{Strike price}} {sign} \text{{Price per share}}"
    )
    show_math(f"{strike} {sign} {price}", even)
    part = "lose only part of what you paid" if buying else "keep only part of what you were paid"
    write(f"If {ticker} ends between {low} and {high}, you {part}.")

    with st.container(key="graph"):
        write("**Your profit or loss on the end date**")
        st.altair_chart(
            profit_chart(trade, breakeven),
            alt=f"You make money if {ticker} ends {win} {even} and lose money {lose} it",
        )

    best, worst = numbers["max_profit"], numbers["max_loss"]
    best_text = "no limit" if best is None else money(best)
    worst_text = "no limit" if worst is None else money(worst)
    write(f"**Most you can make:** {best_text}. **Most you can lose:** {worst_text}.")


def show_reason(trade, numbers):
    """Section 4: why people make this trade, and the catch."""
    ticker, strike = trade["ticker"], money(trade["strike"])
    premium, even = money(numbers["premium"]), money(numbers["breakeven"])
    shares = f"{numbers['shares']:,}"
    full_price = money(numbers["shares"] * trade["strike"])

    if trade["action"] == "buy" and trade["kind"] == "call":
        reason = (
            f"Because they think {ticker}'s price will rise a lot.\n\n"
            f"Buying {shares} shares at {strike} would take {full_price}. The option "
            f"only costs {premium}, and it still gains if the price rises enough."
        )
        catch = f"{ticker} must rise above {even} by the end date."
    elif trade["action"] == "buy":
        reason = (
            f"Because they think {ticker}'s price will fall a lot.\n\n"
            f"Some people also buy puts like insurance. If they own {ticker} shares, "
            f"the put lets them still sell at {strike} if the price drops."
        )
        catch = f"{ticker} must fall below {even} by the end date."
    elif trade["kind"] == "call":
        reason = (
            f"Because they think {ticker} will stay below {strike}. If they're "
            f"right, they keep the {premium}."
        )
        catch = (
            f"you can only ever make {premium}, but if {ticker} shoots up, there is "
            "no limit to what you can lose."
        )
    else:
        reason = (
            f"Because they think {ticker} will stay above {strike}. If they're "
            f"right, they keep the {premium}. Some are also happy to buy "
            f"the shares at {strike}."
        )
        catch = (
            f"you can only ever make {premium}, but if {ticker} crashes, you could "
            f"lose up to {money(numbers['max_loss'])}."
        )

    if trade["action"] == "buy":
        catch += " If it moves too late, you can still lose everything you paid."
    st.subheader(f"4. Why would someone {trade['action']} this?", divider="blue")
    write(reason)
    write(f"**The catch:** {catch}")


def show_leaving_early(trade):
    """Section 5: you don't have to wait for the end date."""
    price, strike = money(trade["price"]), money(trade["strike"])
    st.subheader("5. Do you have to wait until the end date?", divider="violet")

    if trade["action"] == "buy":
        use = "buy" if trade["kind"] == "call" else "sell"
        write(f"""
No. You can usually sell the option to someone else before then. Its price changes with the stock price, the time left, and how much people expect the stock to move.

So there are two ways to make money:
1. Use the option to {use} shares at {strike}.
2. Sell the option itself for more than the {price} per share you paid.
""")
        idea = (
            f"A {trade['kind']} is not a promise that the stock will "
            f"{'rise' if trade['kind'] == 'call' else 'fall'}. You pay for the right "
            f"to {use} shares at a fixed price. If you never get to use it, you lose "
            "what you paid."
        )
    else:
        write(f"""
No. You can usually buy the same option back before then, which ends your duty.

- If it costs **less** than the {price} per share you were paid, you make money.
- If it costs **more**, you lose money.

The buyer can often choose to use the option early too, so you may not get to pick when it ends.
""")
        idea = (
            "Selling an option means getting paid now for taking on a risk. The "
            "most you can make is what you were paid, and you can lose far more."
        )
    st.info(idea, title="The big idea", icon=":material/lightbulb:")


def show_summary(numbers):
    """Three big numbers at the top, so the main points are seen first."""
    best, worst = numbers["max_profit"], numbers["max_loss"]
    summary = [
        ("Most you can lose", worst, ":material/trending_down:"),
        ("Breakeven price", numbers["breakeven"], ":material/balance:"),
        ("Most you can make", best, ":material/trending_up:"),
    ]
    with st.container(key="summary"):
        for column, (label, amount, icon) in zip(st.columns(3), summary):
            value = "No limit" if amount is None else safe(money(amount))
            column.metric(label, value, icon=icon, border=True)


def show_explanation(trade):
    """Show the whole explanation, one section at a time."""
    numbers = work_out_numbers(trade)
    if trade["action"] == "sell":
        st.warning(
            "Selling options can lose much more than you're paid. This assumes "
            "you're opening a new trade and don't own the shares."
        )
    show_summary(numbers)
    show_meaning(trade, numbers)
    show_scenarios(trade, numbers)
    show_breakeven(trade, numbers)
    show_reason(trade, numbers)
    show_leaving_early(trade)
    st.caption(
        "The app doesn't know today's real prices; it only uses the numbers you "
        "typed. It leaves out broker fees. This is an explanation, not financial "
        "advice."
    )
