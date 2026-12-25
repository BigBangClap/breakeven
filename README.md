# BreakEven

**See what a NIFTY options trade could do to your money, in plain English.**

**[Try BreakEven online](https://smallbreakeven.streamlit.app/)**. There's nothing to install and no sign-in. If the app is asleep, click the button to wake it up.

Options are confusing, and beginners can lose money because they don't understand what they're buying. NIFTY is an index that follows 50 big Indian companies. BreakEven takes one NIFTY trade and answers three questions:

1. What's the most I can lose?
2. Where does NIFTY need to end for me to break even?
3. What's the most I can make?

![BreakEven showing an example trade: most you can lose ₹9,750, most you can make no limit, breakeven 24,150](images/screenshot.png)

## What it does

- **Three ways to start:** see an example, build your own trade by answering simple questions, or type one in
- **Plain-English explanations** with the math one click away, for buying or selling calls, puts, straddles and strangles
- **Three possible endings** for every trade: NIFTY ends low, in the middle or high
- **A graph** of the profit or loss at different NIFTY levels
- **Optional AI** (turned off in the online version) that understands messy sentences like "grab me 2 lots of the nifty 24000 call, paid 150"

## An example

`Buy 1 lot 24000 call at 150` means paying ₹150 per unit for a deal that pays you if NIFTY ends above 24,000. The app counts 65 units in one lot.

| Question | Math | Answer |
|---|---|---|
| What does it cost? | ₹150 × 65 units | ₹9,750, which is also the most you can lose |
| Where do you break even? | 24,000 + 150 | 24,150 |
| What if NIFTY ends at 24,350? | (24,350 − 24,000) × 65 − ₹9,750 | ₹13,000 profit |

## Where the numbers come from

BreakEven doesn't use live market data. It works only with the numbers you enter, and the examples are made up. The lot size is set in `payoff_engine.py`, and the exchange (NSE) can change it. If the AI is turned on, it only helps read your sentence. The math is always done by the app's own code.

## Run it on your computer

You need [Python](https://www.python.org/downloads/). BreakEven was built and tested with Python 3.15.

On a Mac, run these in a terminal:

```
git clone https://github.com/BigBangClap/breakeven.git
cd breakeven
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

On Windows, use `py -m venv .venv` and `.venv\Scripts\activate` for the third and fourth lines.

### Turn on the AI (optional)

Everything else works without it. To turn it on, get an API key from the [Claude Console](https://platform.claude.com), then make a file called `.env` in the project folder with this line:

```
ANTHROPIC_API_KEY=your-key-here
```

Using the AI costs a small amount each time. Never share your key or upload the `.env` file.

## How the code is organized

| File | What it does |
|---|---|
| `app.py` | The page and the three ways to start |
| `nifty.py` | The examples, questions, explanations and graph |
| `payoff_engine.py` | Does the math |
| `trade_reader.py` | Reads a typed trade |
| `ai_reader.py` | Uses Claude to read messy sentences |
| `style.css` | The background, cards and buttons |
| `test_*.py` | Automatic checks for the math and the reader |

## Good to know

- The results are for holding the option until it expires, and they leave out broker fees and taxes.
- BreakEven is for learning. It can't place trades, and it isn't financial advice.

Made with Python and [Streamlit](https://streamlit.io), with help from Claude Code.
