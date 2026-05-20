import os
import requests
import logging
from typing import Optional, Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_av_secret() -> str:
    """Retrieves API Key from environment or Secret Manager."""
    # Priority: Environment variable -> Google Secret Manager (if implemented)
    api_key = os.environ.get("ALPHA_VANTAGE_API_KEY")
    if not api_key:
        # Fallback to a hardcoded 'demo' only for testing; 
        # In production, this should raise an error.
        return "demo" 
    return api_key

def _call_av_api(params: Dict[str, str]) -> Dict[str, Any]:
    """Base helper to handle requests and API limits."""
    base_url = "https://www.alphavantage.co/query"
    params["apikey"] = get_av_secret()
    
    try:
        response = requests.get(base_url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        # Alpha Vantage returns error messages inside a 200 OK response sometimes
        if "Error Message" in data:
            return {"error": data["Error Message"]}
        if "Note" in data:
            return {"error": "API Rate Limit reached (Alpha Vantage standard is 25 requests/day)."}
            
        return data
    except Exception as e:
        logger.error(f"Alpha Vantage Request Failed: {e}")
        return {"error": str(e)}

# --- TOOLSET FOR THE ADK ---

def av_search_company(keywords: str) -> str:
    """Find ticker symbols based on a company name."""
    data = _call_av_api({"function": "SYMBOL_SEARCH", "keywords": keywords})
    if "error" in data: return f"Search Error: {data['error']}"
    
    matches = data.get("bestMatches", [])
    if not matches: return f"No tickers found for '{keywords}'."
    
    results = [f"Found {len(matches)} matches:"]
    for m in matches[:5]: # Top 5 results
        results.append(f"- {m['1. symbol']} | {m['2. name']} ({m['4. region']})")
    return "\n".join(results)

def av_get_market_movers() -> str:
    """Get top gainers, losers, and most active US stocks."""
    data = _call_av_api({"function": "TOP_GAINERS_LOSERS"})
    if "error" in data: return f"Market Data Error: {data['error']}"

    summary = ["**Top US Market Movers:**"]
    
    # Gainers
    gainers = [f"{x['ticker']} (+{x['change_percentage']})" for x in data.get('top_gainers', [])[:5]]
    summary.append(f"📈 **Top Gainers:** {', '.join(gainers)}")
    
    # Losers
    losers = [f"{x['ticker']} ({x['change_percentage']})" for x in data.get('top_losers', [])[:5]]
    summary.append(f"📉 **Top Losers:** {', '.join(losers)}")
    
    return "\n".join(summary)

def av_get_company_insight(ticker: str) -> str:
    """Get a deep dive: Overview, PE, Market Cap, and Dividend data."""
    data = _call_av_api({"function": "OVERVIEW", "symbol": ticker})
    if "error" in data or not data: return f"Insight Error: {data.get('error', 'No data found')}"

    return (f"**Company Insight: {data.get('Name')} ({ticker})**\n"
            f"- Sector: {data.get('Sector')} | Industry: {data.get('Industry')}\n"
            f"- Market Cap: ${int(data.get('MarketCapitalization', 0)):,}\n"
            f"- P/E Ratio: {data.get('PERatio')} | Dividend Yield: {data.get('DividendYield')}%\n"
            f"- 52 Week High/Low: {data.get('52WeekHigh')} / {data.get('52WeekLow')}\n"
            f"- Description: {data.get('Description')[:200]}...")

def av_get_quote(ticker: str) -> str:
    """Get real-time price and volume."""
    data = _call_av_api({"function": "GLOBAL_QUOTE", "symbol": ticker})
    if "error" in data: return data["error"]
    
    q = data.get("Global Quote", {})
    if not q: return f"No quote found for {ticker}."
    
    return (f"**Stock Quote: {ticker}**\n"
            f"- Price: ${float(q.get('05. price', 0)):.2f}\n"
            f"- Change: {q.get('09. change')} ({q.get('10. change percent')})\n"
            f"- Volume: {int(q.get('06. volume', 0)):,}")

def av_get_financials(ticker: str, stmt_type: str = "INCOME_STATEMENT") -> str:
    """
    Fetches financial statements. 
    stmt_type options: INCOME_STATEMENT, BALANCE_SHEET, CASH_FLOW
    """
    data = _call_av_api({"function": stmt_type, "symbol": ticker})
    if "error" in data: return data["error"]
    
    reports = data.get("annualReports", [])
    if not reports: return f"No financial reports found for {ticker}."
    
    latest = reports[0]
    date = latest.get("fiscalDateEnding")
    
    if stmt_type == "INCOME_STATEMENT":
        return (f"**Annual Income Statement ({ticker}) - {date}**\n"
                f"- Gross Profit: ${int(latest.get('grossProfit', 0)):,}\n"
                f"- Net Income: ${int(latest.get('netIncome', 0)):,}")
    elif stmt_type == "BALANCE_SHEET":
        return (f"**Annual Balance Sheet ({ticker}) - {date}**\n"
                f"- Total Assets: ${int(latest.get('totalAssets', 0)):,}\n"
                f"- Total Liabilities: ${int(latest.get('totalLiabilities', 0)):,}")
    
    return f"Data found for {ticker} on {date}."