from utils.perplexity_client import ask

def analyze_real_time_stock_data(stock_data, api_key):
    """Analyze historical price data text. Returns {"content", "citations"} or {"error"}."""
    return ask(
        stock_data,
        api_key,
        system="Act as an Experienced sucessful/profitable Indian stock market investor. Analyse give historical stock price data and provide insights on the investment tip or advice provided by the user. Provide a detailed analysis including potential risks, market conditions, and any relevant historical data that supports your analysis. Recommendation based on the analysis Conclude with BUY HOLD SELL at current price and target price with with approximate timeline. "
               "Predict stock price for next 10 days based on the historical data provided.",
        effort="low",  # replaces sonar-reasoning-pro
    )
