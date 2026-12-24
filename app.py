from pathlib import Path

import streamlit as st

from ai_reader import AIReaderError, ai_is_ready, tidy_with_ai
from beginner import build_trade, choose_example
from explain import safe, show_explanation
from nifty import show_nifty
from trade import read_trade


def type_trade():
    """The box for people who already have a trade. Returns the trade, or None."""
    text = st.text_area(
        "Describe your trade", placeholder="Buy 1 AAPL 200 call for $5", max_chars=500
    )
    st.caption(safe("Use the price per share: $5 means $500 for one contract."))

    use_ai = ai_is_ready()
    if use_ai:
        st.caption("If I can't read your sentence myself, I send it to Claude (AI).")

    if not st.button("Explain my trade", type="primary"):
        return None

    trade = read_trade(text)
    problem = (
        "I couldn't read that trade. Try writing it like: Buy 1 AAPL 200 call for $5"
    )

    # Only ask the AI when our own free reader couldn't understand
    if trade is None and use_ai and text.strip():
        try:
            with st.spinner("Reading your trade..."):
                sentence = tidy_with_ai(text)
            trade = read_trade(sentence)
            st.info(safe(f"I read that as: **{sentence}**. Is that right?"))
        except AIReaderError as error:
            problem = str(error)

    if trade is None:
        st.warning(safe(problem))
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
    st.title("BreakEven", text_alignment="center")
    st.markdown(
        "See what an options trade could do to your money, in plain English.",
        text_alignment="center",
    )

# Four ways to start, depending on how much the person already knows
ways_to_start = {
    ":material/lightbulb: **I'm new** *Show me an example*": choose_example,
    ":material/tune: **Build your own** *Pick your own numbers*": build_trade,
    ":material/edit: **I have a trade** *Type it in yourself*": type_trade,
    ":material/show_chart: **NIFTY strategies** *Straddles, strangles and more*": show_nifty,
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
    if trade["kind"] == "put" and trade["price"] >= trade["strike"]:
        st.warning(
            "The option costs as much as its strike price or more, which doesn't "
            "happen in real life. Please check the numbers."
        )
    else:
        show_explanation(trade)
