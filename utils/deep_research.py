from utils.perplexity_client import ask

def perform_market_analysis(prompt, api_key):
    return ask(prompt, api_key, system="Perform a detailed market analysis based on the provided prompt.")
