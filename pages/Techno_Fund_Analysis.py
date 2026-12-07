import streamlit as st
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
from utils.perplexity_client import ask
from utils.perplexity_key import get_perplexity_api_key

PERSONA = "Act as an Experienced sucessful/profitable Indian stock market investor. "
NO_DISCLAIMER = (
    " Do not add any disclaimer that I am not a SEBI-registered investment advisor or AI-generated content"
    " Because explicitly I have informed users."
)
# The Agent API's default instructions favour short answers; this keeps the report-length depth the old chain had.
ANALYST_SYSTEM = (
    "You are a senior Indian equity research analyst. Write a thorough, report-style answer of roughly 1,500-2,000 words "
    "with clear headings, tables of figures and detailed reasoning for every point the user lists, using the latest data. "
    "Do not summarise or skip items. If the user asks for a specific format or length, follow that exactly."
)
COMPANY_ANALYSIS = (
    "Provide a comprehensive analysis of the given {name}. This should include a thorough evaluation of the company financial health, its competitive position in the industry, and any macroeconomic factors that could impact its performance. The analysis should also include an assessment of the stock's valuation, taking into account its projected earnings growth and other key financial metrics. Based on your analysis, provide a recommendation on whether to buy, hold, or sell the stock. Your analysis should be backed with supporting data and reasoning. "
)

# Load NSE_EQUITYS.csv file
file_path = "./src/NSE_EQUITYS.csv"
try:
    nse_data = pd.read_csv(file_path)
    company_names = nse_data["NAME OF COMPANY"].tolist()
except Exception as e:
    st.error(f"Failed to load NSE data: {str(e)}")
    st.stop()

st.title("Techno Fundamental Analysis")
st.write("### Select a Company")

selected_company = st.selectbox("Choose a company for analysis:", company_names)

api_key = get_perplexity_api_key(show_warning=True)
if not api_key:
    st.stop()

symbol = nse_data[nse_data["NAME OF COMPANY"] == selected_company].iloc[0]["SYMBOL"]
listed_name = f"{symbol}:{selected_company}"
st.write(f"**Selected Company:** {listed_name}")


def step(prompt):
    # "low" effort replaces the retired sonar-reasoning-pro used by the old LangChain chain
    return ask(PERSONA + prompt + NO_DISCLAIMER, api_key, system=ANALYST_SYSTEM, effort="low")


def content_or_stop(result):
    if "error" in result:
        st.error(f"Error: {result['error']}")
        st.stop()
    return result["content"]


if st.button("Do Through Fundamental Analysis"):
    market_prompt = (
        COMPANY_ANALYSIS.format(name=listed_name)
        + f"📈 For {listed_name}, provide detailed and up-to-date financial data. Include current stock price, "
        "volume, key financial ratios (e.g., P/E, P/B, dividend yield), recent price trends, and relevant market indicators."
    )
    sentiment_prompt = (
        COMPANY_ANALYSIS.format(name=listed_name)
        + f"Also For {listed_name}, analyze recent news articles, social media posts, and expert commentary. "
        "Summarize the prevailing sentiment, highlight any key events, and note emerging trends that may impact the stock."
    )
    macro_prompt = (
        f"🌐 For {listed_name}, analyze the current macro-economic environment. "
        "Include key indicators such as GDP growth, inflation rates, interest rates, unemployment trends, "
        "and central bank policies. Summarize how these factors could impact the overall market and the asset."
    )
    # Steps 1-3 don't depend on each other, so they run in parallel
    with st.spinner("Steps 1-3 of 5: market data, sentiment and macro-economic analysis (in parallel)..."):
        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(step, [market_prompt, sentiment_prompt, macro_prompt]))
    market_data, sentiment, macro = (content_or_stop(r) for r in results)

    with st.spinner("Step 4/5: trading strategy..."):
        strategy = content_or_stop(step(
            f"📊 Using the detailed market data:\n{market_data}\n"
            f"the sentiment analysis:\n{sentiment}\n"
            f"and the macro-economic analysis:\n{macro}\n"
            "develop a sophisticated trading strategy. Outline a clear asset allocation, specify entry and exit points, "
            "detail risk management measures, and provide estimated expected returns. If applicable, incorporate algorithmic signals."
        ))
    with st.spinner("Step 5/5: risk assessment..."):
        risk = content_or_stop(step(
            f"⚠️ Evaluate the following trading strategy:\n{strategy}\n"
            "Identify potential risks such as market volatility, liquidity issues, or unexpected market events. "
            "Summarize your risk assessment in 4 concise bullet points, and state in the final bullet point whether the strategy meets an acceptable risk tolerance.  "
            "At the end of analysis recommend with BUY at PRICE , SELL At Pirce or HOLD."
        ))

    for title, text in [
        ("📈 Market Data Retrieved:", market_data),
        ("📰 Market Sentiment Analysis:", sentiment),
        ("🌐 Macro-Economic Analysis:", macro),
        ("📊 Developed Trading Strategy:", strategy),
        ("⚠️ Risk Assessment:", risk),
    ]:
        st.title(title)
        st.write("--------------------------------------------------")
        st.write(text)

st.markdown(
    '''
    <style>
    .streamlit-expanderHeader {
        background-color: blue;
        color: white; # Adjust this for expander header color
    }
    .streamlit-expanderContent {
        background-color: blue;
        color: white; # Expander content color
    }
    </style>
    ''',
    unsafe_allow_html=True
)

footer="""<style>

.footer {
position: fixed;
left: 0;
bottom: 0;
width: 100%;
background-color: #2C1E5B;
color: white;
text-align: center;
}
</style>
<div class="footer">
<p>Developed with ❤️ by <a style='display: inline; text-align: center;' href="https://www.linkedin.com/in/mahantesh-hiremath/" target="_blank">MAHANTESH HIREMATH</a></p>
</div>
"""
st.markdown(footer,unsafe_allow_html=True)
