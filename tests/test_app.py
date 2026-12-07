"""Run: python -m pytest tests -q   (live tests need PERPLEXITY_API_KEY in .env, otherwise they skip)."""
import os
import sys
import types
from pathlib import Path

import pytest
from dotenv import load_dotenv
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")
LIVE_KEY = os.getenv("PERPLEXITY_API_KEY", "")

from utils import (RealTime_stock_price_analysis as rt, deep_research, finance_utils, fire_planner,
                   get_market_insights as gmi, perplexity_client as pc, portfolio_analysis as pa, tip_analysis)

AGENT_OK = {
    "status": "completed",
    "output": [
        {"type": "search_results", "results": [{"id": 1, "title": "t", "url": "https://example.com/a"},
                                                {"id": 2, "title": "t", "url": "https://example.com/a"}]},
        {"type": "message", "content": [{"type": "output_text", "text": "Hello [1]"}]},
    ],
}
PORTFOLIO = "INSTRUMENT\tQTY.\tAVG. COST\tLTP\tINVESTED\tCUR. VAL\tP&L\nASIANPAINT\t15\t2586.67\t2353.15\t38800\t35297.25\t-3502.75\n"


class FakeResp:
    def __init__(self, body, status=200):
        self._body, self.status_code, self.ok = body, status, status < 400
        self.headers = {"Retry-After": "1"}

    def json(self):
        return self._body


@pytest.fixture
def fake_api(monkeypatch):
    calls = []

    def post(url, json=None, headers=None, timeout=None):
        calls.append((url, json, headers))
        return FakeResp(AGENT_OK)

    monkeypatch.setattr(pc.requests, "post", post)
    return calls


# ---------- client ----------
def test_parse_dedupes_citations_and_reads_text():
    assert pc.parse_agent_response(AGENT_OK) == {"content": "Hello [1]", "citations": ["https://example.com/a"]}


def test_parse_errors():
    assert "error" in pc.parse_agent_response({"output": []})
    assert "error" in pc.parse_agent_response({"error": {"message": "boom"}})


def test_ask_request_shape(fake_api):
    pc.ask("q", "KEY", system="sys", effort="low")
    url, body, headers = fake_api[0]
    assert url == "https://api.perplexity.ai/v1/agent"
    assert body["effort"] == "low" and body["input"] == "q" and body["instructions"] == "sys"
    assert body["tools"][0]["type"] == "web_search" and "model" not in body and "messages" not in body
    assert headers["Authorization"] == "Bearer KEY"


def test_ask_http_error(monkeypatch):
    monkeypatch.setattr(pc.requests, "post", lambda *a, **k: FakeResp({"error": {"message": "bad key"}}, 401))
    assert pc.ask("q", "k") == {"error": "API error 401: bad key"}


def test_ask_retries_on_429(monkeypatch):
    replies = [FakeResp({"error": {"message": "slow down"}}, 429), FakeResp(AGENT_OK)]
    monkeypatch.setattr(pc.requests, "post", lambda *a, **k: replies.pop(0))
    monkeypatch.setattr(pc.time, "sleep", lambda s: None)
    assert pc.ask("q", "k")["content"] == "Hello [1]" and not replies


def test_ask_gives_up_after_max_retries(monkeypatch):
    monkeypatch.setattr(pc.requests, "post", lambda *a, **k: FakeResp({"error": {"message": "slow"}}, 429))
    monkeypatch.setattr(pc.time, "sleep", lambda s: None)
    assert pc.ask("q", "k") == {"error": "API error 429: slow"}


def test_ask_network_error(monkeypatch):
    def boom(*a, **k):
        raise pc.requests.ConnectionError("down")
    monkeypatch.setattr(pc.requests, "post", boom)
    assert "API request failed" in pc.ask("q", "k")["error"]


# ---------- every util keeps its old return contract ----------
def test_utils_contracts(fake_api):
    for r in (deep_research.perform_market_analysis("p", "k"), tip_analysis.analyze_tip_or_advice("p", "k"),
              rt.analyze_real_time_stock_data("p", "k"), gmi.get_market_insights("k"),
              gmi.get_top_gainers_and_losers("k"), fire_planner.generate_fire_plan(30, 50000, 10, 1, 1, 30, "a", "b", "c", "k", "Single", 1)):
        assert r["content"] == "Hello [1]" and r["citations"] == ["https://example.com/a"]
    assert finance_utils.get_top_10_learnings("Book", "k") == "Hello [1]"
    assert "### Sources\n- https://example.com/a" in finance_utils.ask_finance_question("q", "k")
    assert finance_utils.load_books("src/Top50Books.csv")["Book Name"].size > 0


def test_utils_propagate_errors(monkeypatch):
    monkeypatch.setattr(pc.requests, "post", lambda *a, **k: FakeResp({"error": "x"}, 500))
    assert "error" in finance_utils.get_top_10_learnings("Book", "k")
    assert "error" in finance_utils.ask_finance_question("q", "k")
    assert "error" in tip_analysis.analyze_tip_or_advice("p", "k")


def test_portfolio(fake_api):
    out = pa.analyze_portfolio(pa.parse_portfolio_text(PORTFOLIO), "k")
    assert out == [{"stock": "ASIANPAINT", "analysis": "Hello [1]"}]
    with pytest.raises(ValueError, match="Missing required"):
        pa.parse_portfolio_text("A,B\n1,2")


# ---------- pages ----------
@pytest.fixture
def pages_env(monkeypatch, fake_api):
    monkeypatch.setenv("PERPLEXITY_API_KEY", "test-key")
    stub = types.ModuleType("easyocr")
    stub.Reader = lambda *a, **k: None
    monkeypatch.setitem(sys.modules, "easyocr", stub)


def run_page(name):
    at = AppTest.from_file(str(ROOT / "pages" / f"{name}.py"), default_timeout=60).run()
    assert not at.exception, at.exception
    return at


def click(at, label):
    next(b for b in at.button if b.label == label).click().run()
    assert not at.exception, at.exception
    assert not at.error, [e.value for e in at.error]
    return at


def has_text(at, needle):
    return any(needle in str(m.value) for m in list(at.markdown) + list(at.text))


@pytest.mark.parametrize("name", ["Architecture", "Hypothesis", "Stocks_List", "Finance_with_Perplexity", "Market_Indicators",
                                  "Deep_Research", "Tip_Tester", "Portfolio_Analysis", "Financial_Independence",
                                  "Techno_Fund_Analysis", "Fetch_real_time_stock_data"])
def test_page_loads(pages_env, name):
    run_page(name)


def test_page_market_indicators(pages_env):
    assert has_text(click(run_page("Market_Indicators"), "Get Latest Market Insights"), "Hello")


def test_page_finance(pages_env):
    at = run_page("Finance_with_Perplexity")
    click(at, "Summarize Top 10 Learnings")
    at.text_area[0].set_value("what is nifty?").run()
    assert has_text(click(at, "Get Answer"), "Hello")


def test_page_deep_research(pages_env):
    at = run_page("Deep_Research")
    at.text_area(key="user_prompt").set_value("x").run()
    assert has_text(click(at, "Run Market Analysis"), "Hello")


def test_page_tip_tester(pages_env):
    at = run_page("Tip_Tester")
    at.text_area[0].set_value("buy xyz").run()
    assert has_text(click(at, "Run Deep Analysis for Tip or Advice"), "Hello")


def test_page_portfolio(pages_env):
    at = run_page("Portfolio_Analysis")
    at.text_area[0].set_value(PORTFOLIO).run()
    assert has_text(click(at, "Run Portfolio Analysis"), "Hello")


def test_page_fire(pages_env):
    assert has_text(click(run_page("Financial_Independence"), "Run FIRE Planner"), "Hello")


def test_page_techno(pages_env, fake_api):
    at = click(run_page("Techno_Fund_Analysis"), "Do Through Fundamental Analysis")
    assert len(fake_api) == 5 and has_text(at, "Hello")


def test_page_without_key_stops_cleanly(monkeypatch):
    monkeypatch.delenv("PERPLEXITY_API_KEY", raising=False)
    at = run_page("Techno_Fund_Analysis")
    assert at.warning


# ---------- live (real Perplexity key) ----------
live = pytest.mark.skipif(not LIVE_KEY, reason="PERPLEXITY_API_KEY not set in .env")


@live
def test_live_all_modules():
    results = {
        "ask": pc.ask("Reply with the single word OK.", LIVE_KEY),
        "deep_research": deep_research.perform_market_analysis("One sentence: size of Indian IT sector.", LIVE_KEY),
        "tip": tip_analysis.analyze_tip_or_advice("Buy RELIANCE for 5% in a week", LIVE_KEY),
        "realtime": rt.analyze_real_time_stock_data("Stock Code: ITC\nLatest Close Price: 430.00\nPrice Change: 2.0", LIVE_KEY),
        "insights": gmi.get_market_insights(LIVE_KEY),
        "gainers": gmi.get_top_gainers_and_losers(LIVE_KEY),
        "fire": fire_planner.generate_fire_plan(30, 50000, 10, 25000, 10000, 30, "mutual funds", "freelancing", "coding", LIVE_KEY),
        "learnings": finance_utils.get_top_10_learnings("Rich Dad Poor Dad", LIVE_KEY),
        "finance_qa": finance_utils.ask_finance_question("What is the Nifty 50?", LIVE_KEY),
    }
    portfolio = pa.analyze_portfolio(pa.parse_portfolio_text(PORTFOLIO), LIVE_KEY)[0]["analysis"]
    for name, r in {**results, "portfolio": portfolio}.items():
        assert not (isinstance(r, dict) and "error" in r), (name, r)
        text = r["content"] if isinstance(r, dict) else r
        assert text.strip() and not text.startswith("Error"), (name, r)
        if name in ("ask", "deep_research", "insights", "gainers"):
            assert isinstance(r["citations"], list)
