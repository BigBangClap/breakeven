from pathlib import Path

import streamlit as st

from ai_reader import AIReaderError, ai_is_ready, read_with_ai
from nifty import ask_strategy, choose_example, describe, show_trade
from trade_reader import general_hint, read_nifty_trade, what_is_missing

HOW_TO_WRITE = "Try writing it like: Buy a 24000 straddle, call 150, put 140"


def type_trade():
    """The box for people who already have a trade. Returns the trade, or None."""
    text = st.text_area(
        "Describe your NIFTY trade",
        placeholder="Buy a 24000 straddle, call 150, put 140",
        max_chars=500,
    )
    st.caption(
        "Give the premium per unit, as your broker app shows it. "
        "More examples: *Sell 2 lots 24200 call at 80* or "
        "*Buy 23800/24200 strangle, call 80, put 70*."
    )

    use_ai = ai_is_ready()
    if use_ai:
        st.caption("If I can't read your sentence myself, I send it to Claude (AI).")

    if not st.button("Explain my trade", type="primary"):
        return None

    trade = read_nifty_trade(text)
    missing = what_is_missing(text) if trade is None else None
    problem = missing or general_hint(text) or f"I couldn't read that trade. {HOW_TO_WRITE}"

    # Only ask the AI when our own free reader couldn't tell what's wrong
    if trade is None and missing is None and use_ai and text.strip():
        try:
            with st.spinner("Reading your trade..."):
                trade = read_with_ai(text)
        except AIReaderError as error:
            problem = str(error)

    if trade is None:
        st.warning(problem.replace("$", r"\$"))
    else:
        st.info(f"I read that as: **{describe(trade)}**. Is that right?")
    return trade


# The name and picture on the browser tab
st.set_page_config(page_title="BreakEven", page_icon="⚖️")

# The styling, and the soft shapes that drift behind the page
st.html(Path(__file__).with_name("style.css"))
st.html(
    '<div aria-hidden="true">'
    '<div class="blob blob-violet"></div><div class="blob blob-blue"></div>'
    '<div class="blob blob-orange"></div><div class="blob blob-pink"></div>'
    "</div>"
)

# The big heading at the top of the page
with st.container(key="hero"):
    st.title("BreakEven", anchor=False, text_alignment="center")
    st.markdown(
        "See what a NIFTY options trade could do to your money, in plain English.",
        text_alignment="center",
    )
    st.markdown(
        "**What's an option?** It's a deal you pay a fee for. "
        "It pays you if NIFTY moves your way by a set date.",
        text_alignment="center",
    )

# Three ways to start, depending on how much the person already knows
ways_to_start = {
    ":material/lightbulb: **I'm new** *Show me an example*": choose_example,
    ":material/tune: **Build your own** *Pick your own numbers*": ask_strategy,
    ":material/edit: **I have a trade** *Type it in yourself*": type_trade,
}
way = st.segmented_control(
    "How do you want to start?",
    list(ways_to_start),
    default=list(ways_to_start)[0],
    key="way",
    width="stretch",
)
trade = ways_to_start[way]() if way else None

if trade is not None:
    show_trade(trade)
