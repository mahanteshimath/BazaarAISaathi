from utils.perplexity_client import ask

def analyze_tip_or_advice(tip_text, api_key):
    """Analyze an investment tip. Returns {"content", "citations"} or {"error"}."""
    return ask(
        tip_text,
        api_key,
        system="Act as an Experienced sucessful/profitable Indian stock market investor. Do Not add any disclaimer that I am not SEBI registered investment advisor or AI generated content. Analyze the following investment tip or advice. Provide a detailed analysis including potential risks, opportunities, and overall feasibility.",
    )
