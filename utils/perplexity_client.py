import time

import requests

AGENT_URL = "https://api.perplexity.ai/v1/agent"
MAX_RETRIES = 6  # on 429 (low usage tiers allow ~1 request/second)


def parse_agent_response(result):
    """Turn an Agent API response into {"content", "citations"} or {"error"}."""
    if result.get("error"):
        return {"error": str(result["error"])}

    text, citations = [], []
    for item in result.get("output", []):
        if item.get("type") == "message":
            text += [c.get("text", "") for c in item.get("content", []) if c.get("type") == "output_text"]
        elif item.get("type") == "search_results":
            for r in item.get("results", []):
                url = r.get("url")
                if url and url not in citations:
                    citations.append(url)

    content = "".join(text).strip()
    if not content:
        return {"error": f"Empty response (status: {result.get('status', 'unknown')})."}
    return {"content": content, "citations": citations}


def ask(prompt, api_key, system=None, effort="fast", timeout=180):
    """Call the Perplexity Agent API (replacement for the retired Sonar chat completions)."""
    payload = {
        "effort": effort,
        "input": prompt,
        "tools": [{"type": "web_search", "user_location": {"country": "IN"}}],
    }
    if system:
        payload["instructions"] = system

    try:
        for attempt in range(MAX_RETRIES + 1):
            response = requests.post(
                AGENT_URL,
                json=payload,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                timeout=timeout,
            )
            if response.status_code != 429 or attempt == MAX_RETRIES:
                break
            # Retry-After is in seconds; floor it so parallel callers spread out
            time.sleep(min(max(float(response.headers.get("Retry-After", 1)), 1) + attempt, 30))
        body = response.json()
    except requests.RequestException as e:
        return {"error": f"API request failed: {e}"}
    except ValueError as e:
        return {"error": f"Failed to parse response: {e}"}

    if not response.ok:
        err = body.get("error", body) if isinstance(body, dict) else body
        message = err.get("message", err) if isinstance(err, dict) else err
        return {"error": f"API error {response.status_code}: {message}"}
    return parse_agent_response(body)
