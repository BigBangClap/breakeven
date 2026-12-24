import streamlit as st

from ai_reader import AIReaderError, ai_is_ready, tidy_with_ai
from explain import safe, show_explanation
from trade import read_trade

# The big heading at the top of the page
st.title("Breakeven")

# A box the user can type in; whatever they type is saved in "text"
text = st.text_area(
    "Describe your trade", placeholder="Buy 1 AAPL 200 call for $5", max_chars=500
)
st.caption(safe("Use the price per share: $5 means $500 for one contract."))

use_ai = ai_is_ready()
if use_ai:
    st.caption("If I can't read your sentence myself, I send it to Claude (AI).")

if st.button("Explain my trade"):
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
    elif trade["kind"] == "put" and trade["price"] >= trade["strike"]:
        st.warning(
            "That put's price is as high as its strike price or higher, which "
            "doesn't happen in real life. Please check the numbers."
        )
    else:
        show_explanation(trade)
