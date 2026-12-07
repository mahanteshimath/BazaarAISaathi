import pandas as pd
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from utils.perplexity_client import ask

REQUIRED_COLUMNS = ["INSTRUMENT", "QTY.", "AVG. COST", "LTP", "INVESTED", "CUR. VAL", "P&L"]

def _analyze_row(row, api_key):
    stock_info = f"INSTRUMENT: {row['INSTRUMENT']}, QTY: {row['QTY.']}, AVG. COST: {row['AVG. COST']}, LTP: {row['LTP']}, INVESTED: {row['INVESTED']}, CUR. VAL: {row['CUR. VAL']}, P&L: {row['P&L']}"
    prompt = f"""
        Act as an Experienced sucessful/profitable Indian stock market invester. Do Not add any disclaimer that I am not SEBI registered investment advisor or AI generated content. Analyze the following stock from a portfolio and provide a clear recommendation (BUY, SELL, or HOLD).\n
        Stock details: {stock_info}\n
        For BUY: Suggest a price range to accumulate.\n        For SELL: Suggest a target price and reason.\n        For HOLD: Give a reason for holding.\n        Use fundamental and technical reasoning.\n        """
    result = ask(prompt, api_key, system="You are a stock market analysis expert.")
    analysis = result["content"] if "content" in result else f"Error: {result['error']}"
    return {"stock": row["INSTRUMENT"], "analysis": analysis}

def analyze_portfolio(df, api_key):
    """
    Analyze each stock in the portfolio and provide a recommendation (BUY, SELL, HOLD) with reasoning and price targets.
    """
    rows = [row for _, row in df.iterrows()]
    # ponytail: fixed 4 workers, tune if Perplexity rate limits get hit
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lambda row: _analyze_row(row, api_key), rows))

def _validate(df):
    df.columns = df.columns.astype(str).str.strip()
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required column(s): {', '.join(missing)}")
    return df

def parse_portfolio_file(uploaded_file):
    """
    Parse uploaded CSV or Excel file into a DataFrame.
    """
    if uploaded_file.name.endswith('.csv'):
        df = pd.read_csv(uploaded_file)
    elif uploaded_file.name.endswith(('.xls', '.xlsx')):
        df = pd.read_excel(uploaded_file)
    else:
        raise ValueError("Unsupported file format. Please upload a CSV or Excel file.")
    return _validate(df)

def parse_portfolio_text(text):
    """
    Parse pasted text into a DataFrame.
    """
    df = pd.read_csv(StringIO(text), sep='\t|,', engine='python')
    return _validate(df)
