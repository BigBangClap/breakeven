"""Draws the profit and loss chart."""

from decimal import Decimal

import altair as alt
import pandas as pd

from trade import profit_at

BLUE = "#338ced"
GRAY = "#a3a1b8"
GREEN = "#0aac23"
RED = "#dc3c3d"
TEXT = "#f1effa"


def chart_prices(trade, breakeven):
    """Pick stock prices to plot, centered on the strike and breakeven."""
    room = max(trade["strike"] / 10, trade["price"] * 4)
    low = max(min(trade["strike"], breakeven) - room, Decimal(0))
    high = max(trade["strike"], breakeven) + room
    steps = 100
    prices = {low + (high - low) * i / steps for i in range(steps + 1)}
    # Always include the exact points where the line bends or crosses zero
    return sorted(prices | {trade["strike"], breakeven})


def profit_chart(trade, breakeven):
    data = pd.DataFrame(
        {
            "stock": [float(p) for p in chart_prices(trade, breakeven)],
            "profit": [
                float(profit_at(trade, p)) for p in chart_prices(trade, breakeven)
            ],
        }
    )

    x = alt.X(
        "stock:Q",
        title=f"{trade['ticker']} price when the option expires",
        scale=alt.Scale(zero=False, nice=False),
        axis=alt.Axis(format="$,~f", grid=False, tickCount=6),
    )
    y = alt.Y(
        "profit:Q",
        title="Profit or loss",
        axis=alt.Axis(format="$,~f", tickCount=6),
    )
    tooltip = [
        alt.Tooltip("stock:Q", title="Stock price", format="$,.2f"),
        alt.Tooltip("profit:Q", title="Profit or loss", format="$,.2f"),
    ]

    line = alt.Chart(data).mark_line(color=BLUE, strokeWidth=2).encode(x=x, y=y)
    zero = (
        alt.Chart(pd.DataFrame({"profit": [0]}))
        .mark_rule(color=GRAY, strokeWidth=1)
        .encode(y="profit:Q")
    )

    # Color the space where you make money green, and where you lose it red
    prices = data["stock"]
    areas = []
    for name, color, part, shift in [
        ("Profit", GREEN, data["profit"].clip(lower=0), -12),
        ("Loss", RED, data["profit"].clip(upper=0), 14),
    ]:
        side = pd.DataFrame({"stock": prices, "profit": part})
        areas.append(
            alt.Chart(side).mark_area(color=color, opacity=0.28).encode(x=x, y=y)
        )
        # Write what the color means in the middle of that side
        used = prices[part != 0]
        label = pd.DataFrame(
            {"stock": [(used.min() + used.max()) / 2], "profit": [0], "label": [name]}
        )
        areas.append(
            alt.Chart(label)
            .mark_text(color=TEXT, dy=shift, fontSize=14, fontWeight="bold")
            .encode(x="stock:Q", y="profit:Q", text="label:N")
        )

    # A dashed line marking the breakeven price, with its name on top
    mark = alt.Chart(
        pd.DataFrame(
            {"stock": [float(breakeven)], "label": [f"Breakeven ${breakeven:,.2f}"]}
        )
    )
    breakeven_line = mark.mark_rule(
        color=GRAY, strokeWidth=1.5, strokeDash=[6, 4]
    ).encode(x="stock:Q")
    breakeven_label = mark.mark_text(
        color=GRAY, baseline="bottom", dy=-4, fontSize=13
    ).encode(x="stock:Q", y=alt.value(0), text="label:N")

    # Show the exact numbers for whichever point the mouse is nearest to
    hover = alt.selection_point(
        nearest=True, on="pointerover", fields=["stock"], empty=False
    )
    points = (
        alt.Chart(data)
        .mark_circle(color=BLUE, size=80)
        .encode(
            x=x,
            y=y,
            tooltip=tooltip,
            opacity=alt.condition(hover, alt.value(1), alt.value(0)),
        )
        .add_params(hover)
    )

    return alt.layer(
        *areas, zero, breakeven_line, breakeven_label, line, points
    ).properties(
        background="transparent",
        height=340, padding={"top": 24, "left": 5, "right": 15, "bottom": 5}
    )
