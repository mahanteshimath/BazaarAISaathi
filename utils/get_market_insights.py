from utils.perplexity_client import ask

def get_market_insights(api_key):
    return ask(
        "List all Indicators which will help to understand today's Indian Market and also provide the latest news related to these indicators.",
        api_key,
        system="Be precise and concise. Focus on key market indicators and their current values.",
    )

def get_top_gainers_and_losers(api_key):
    return ask(
        "List the top 5 gainers and losers in today's Indian stock market along with their percentage changes.",
        api_key,
        system="Be precise and concise. Focus on the top 5 gainers and losers in today's Indian stock market.",
    )
