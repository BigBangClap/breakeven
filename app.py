import streamlit as st

# The big heading at the top of the page
st.title("Breakeven")

# A box the user can type in; whatever they type is saved in "trade"
trade = st.text_area("Describe your trade")
