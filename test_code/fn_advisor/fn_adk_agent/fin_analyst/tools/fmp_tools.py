# import os
# import requests
# import logging
# from typing import Optional, Dict, Any, List
# from google.cloud import secretmanager
# #from .utils import retry

# #@retry()
# # --- Helper Function from your test script ---
# def get_secret(project_id: str, secret_id: str, version_id: str = "latest") -> str:
#     """Gets secrets frin Google cloud secret manager"""
#     try:
#         client = secretmanager.SecretManagerServiceClient()
#         name = f"projects/{project_id}/secrets/{secret_id}/versions/{version_id}"
#         response = client.access_secret_version(request={"name": name})
#         return response.payload.data.decode("UTF-8").strip()
#     except Exception as e:
#         # Return the error message instead of raising an exception
#         return f"Error fetching secret '{secret_id}': {e}"

# # --- Final corrected FMP tools ---

# #@retry()
# def get_cash_flow_from_fmp(ticker: str) -> str:
#     """Gets the most recent cash flow statement from the FMP API. """
#     project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
#     if not project_id:
#         return "Cash Flow Error: GOOGLE_CLOUD_PROJECT environment variable not set"

#     api_key = get_secret(project_id, "FMP_API_KEY")
#     if "Error fetching secert" in api_key:
#         return f"Cash Flow Error: {api_key}" # Pass the detailed error message

#     try:
#         url = f'https://financialmodelingprep.com/stable/cash-flow-statement?symbol={ticker}&apikey={api_key}'
#         response = response.get(url)
#         response.raise_for_status()
#         data = response.json()

#         if not data:
#             return "Cash FLow: Data unavailable from FMP(API returned no data)"

#         latest_report = data[0]
#         op_cash = latest_report.get('operatingCashFlow')

#         if op_cash is None:
#             return "Cash Flow: Key 'operatingCashFlow' data point missing from FMP"

#         return (f"**Cash Flow (from FMP, Annual):**\n"
#                 f"- From Operations: {op_cash:,}")
#     except Exception as e:
#         return f"Cash FLow Error: An unexpected error occured - {e}"

# #Note: you can apply the same get_secret logic to the backup tools if needed
# # but for now, this will solve the primary cash flow problem.abs

# #@retry()
# def get_income_statement_from_fmp(ticker: str) -> str:
#     """BACKUP TOOL: Gets the most recent income statment from the FMP API"""
#     # this tools can be updated later with the same Secret Manager logic, if yfinance proves too unreliable
#     api_key = os.environ.get("FMP_API_KEY")
#     if not api_key:
#         return "Income Statement Error: FMP_API_KEY not available"
#     # rest of the fn is likely okay for a backup
#     try:
#         url = f'https://financialmodelingprep.com/stable/income-statement?symbol={ticker}&apikey={api_key}'
#         data = requests.get(url).json()
#         if not data: return "Income statment unavailable from FMP"
#         latest = data[0]
#         revenue = latest.get('revenue')
#         net_income = latest.get('netIncome')
#         summary = [f"**Income Statement (from FMP, Annual):**", f"- Total Revenue: {revenue:,}", f"- Net Income: {net_income:,}"]
#         return "\n".join(summary)
#     except Exception:
#         return "Income statement unavailable from FMP"

# #@retry()
# def get_balance_sheet_from_fmp(ticker: str) -> str:
#     """BACKUP TOOL: Gets the most recent balance sheet from the FMP API"""
#     api_key = os.environ.get("FMP_API_KEY")
#     if not api_key:
#         return "Balance Sheet Error: FMP_API_KEY not available"
#     # rest of the fn is likely okay for a backup
#     try:
#         url = f'https://financialmodelingprep.com/stable/balance_sheet-statement?symbol={ticker}&apikey={api_key}'
#         data = requests.get(url).json()
#         if not data: return "Balance Sheet unavailable from FMP"
#         latest = data[0]
#         revenue = latest.get('totalAssets')
#         net_income = latest.get('totalLiabilities')
#         return (f"**Balance Sheet (from FMP, Annual):**\n" 
#                 f"- Total Assets: {assets:,}\n", 
#                 f"- Total Liabilities: {liabilities:,}")
#     except Exception:
#         return "Balance sheet data unavailable from FMP"


####################################################

import os
import requests
import logging
from typing import Optional, Dict, Any, List
from google.cloud import secretmanager

# Configuration
# FMP_BASE_URL = "https://financialmodelingprep.com/api/v3" # Standard API path
# If your plan strictly requires the 'stable' path, change to:
FMP_BASE_URL = "https://financialmodelingprep.com/stable"

#kk=34%^!#DSZ
def get_secret(secret_id: str) -> Optional[str]:
    """Helper to get secrets from Secret Manager with Environment fallback."""
    project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
    
    # 1. Try Secret Manager if Project ID exists
    if project_id:
        try:
            client = secretmanager.SecretManagerServiceClient()
            name = f"projects/{project_id}/secrets/{secret_id}/versions/latest"
            response = client.access_secret_version(request={"name": name})
            return response.payload.data.decode("UTF-8").strip()
        except Exception as e:
            logging.warning(f"Secret Manager failed for {secret_id}: {e}")

    # 2. Fallback to Environment Variables
    return os.environ.get(secret_id)

def _make_request(endpoint: str, params: Dict[str, Any] = None) -> Any:
    """Private helper to handle all FMP API calls."""
    api_key = get_secret("FMP_API_KEY")
    if not api_key:
        return {"error": "API Key not found in Secret Manager or Environment."}

    if params is None:
        params = {}
    params["apikey"] = api_key

    try:
        url = f"{FMP_BASE_URL}/{endpoint}"
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": f"API Request failed: {str(e)}"}

# --- Core Tools for your Financial Advisor ---

def search_company(query: str) -> str:
    """Search for a company to find its ticker symbol."""
    data = _make_request("search", {"query": query, "limit": 5})
    
    if "error" in data: return data["error"]
    if not data: return f"No results found for '{query}'."

    results = [f"Results for '{query}':"]
    for item in data:
        results.append(f"- {item.get('name')} ({item.get('symbol')}): {item.get('currency')} on {item.get('stockExchange')}")
    return "\n".join(results)

def get_company_profile(ticker: str) -> str:
    """Detailed profile: Industry, Description, CEO, and Sector."""
    data = _make_request(f"profile/{ticker}")
    
    if "error" in data: return data["error"]
    if not data: return f"No profile found for ticker {ticker}."

    p = data[0]
    return (f"**Company Profile: {p.get('companyName')} ({ticker})**\n"
            f"- Industry/Sector: {p.get('industry')} | {p.get('sector')}\n"
            f"- CEO: {p.get('ceo')}\n"
            f"- Price: {p.get('price')} {p.get('currency')}\n"
            f"- Description: {p.get('description')[:300]}...")

def get_stock_quote(ticker: str) -> str:
    """Real-time price, change, volume, and day range."""
    data = _make_request(f"quote/{ticker}")
    
    if "error" in data: return data["error"]
    if not data: return f"No quote available for {ticker}."

    q = data[0]
    return (f"**Quote: {q.get('name')} ({ticker})**\n"
            f"- Price: {q.get('price')}\n"
            f"- Day High/Low: {q.get('dayHigh')} / {q.get('dayLow')}\n"
            f"- Change: {q.get('change')} ({q.get('changesPercentage')}%)\n"
            f"- Volume: {q.get('volume'):,}")

def get_income_statement(ticker: str) -> str:
    """Recent annual income statement."""
    data = _make_request(f"income-statement/{ticker}", {"period": "annual", "limit": 1})
    
    if "error" in data: return data["error"]
    if not data: return f"No income statement data for {ticker}."

    latest = data[0]
    return (f"**Income Statement ({ticker}) - {latest.get('date')}**\n"
            f"- Revenue: ${latest.get('revenue'):,}\n"
            f"- Net Income: ${latest.get('netIncome'):,}\n"
            f"- EPS: {latest.get('eps')}")

def get_cash_flow(ticker: str) -> str:
    """Recent annual cash flow statement."""
    data = _make_request(f"cash-flow-statement/{ticker}", {"period": "annual", "limit": 1})
    
    if "error" in data: return data["error"]
    if not data: return f"No cash flow data for {ticker}."

    latest = data[0]
    op_cash = latest.get('operatingCashFlow', 0)
    return (f"**Cash Flow ({ticker}) - {latest.get('date')}**\n"
            f"- Operating Cash Flow: ${op_cash:,}\n"
            f"- Capital Expenditure: ${latest.get('capitalExpenditure', 0):,}")

def get_balance_sheet(ticker: str) -> str:
    """Recent annual balance sheet."""
    data = _make_request(f"balance-sheet-statement/{ticker}", {"period": "annual", "limit": 1})
    
    if "error" in data: return data["error"]
    if not data: return f"No balance sheet data for {ticker}."

    latest = data[0]
    return (f"**Balance Sheet ({ticker}) - {latest.get('date')}**\n"
            f"- Total Assets: ${latest.get('totalAssets', 0):,}\n"
            f"- Total Liabilities: ${latest.get('totalLiabilities', 0):,}\n"
            f"- Cash and Equivalents: ${latest.get('cashAndCashEquivalents', 0):,}")