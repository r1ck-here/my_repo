import yfinance as yf 
import pandas as pd 
#from .utils import retry

#@retry()
def get_price_and_history(ticker: str) -> str: 
		"""Gets current price and a 3-year monthly summary in a robust ASCII table.""" 
		try:
			stock = yf.Ticker(ticker) 
			info = stock.info 
			hist = stock.history(period="3y") 
			if hist.empty or not info.get("regularMarketPrice"): 
				raise ValueError("Missing critical data") 
				
			price = info.get("regularMarketPrice") or info.get("currentPrice") 
			currency = info.get("currency", "")
			price_str = f"**Current Price:** {currency} {price:.2f}" 
			
			if hist.index.tz is not None: 
				hist.index = hist.index.tz_convert('UTC').tz_localize(None)
				
				
			# Use the full 3-year history for the high/low calculation 
			year_high = hist['High'].max() 
			year_low = hist['Low'].min()
			
			monthly = hist['Close'].resample('ME').last()
			
			table_lines = [
					f"**3-Year Monthly Closing Prices:**",
					f"3-Year High: {year_high:.2f}",
					"```", f"{'Month':<10} | {'Price':>12}", "-" * 25,
			]
			# Loop through all 36 months
			for date, value in monthly.items(): 
					table_lines.append(f"{date.strftime('%b %Y'):<10} | {value:>12.2f}")
			table_lines.append("```")
			history_str = "\n".join(table_lines)
			
			return f"{price_str}\n\n{history_str}"
		except Exception as e: 
				return f"Data unavailable from yfinance: {e}"
								
#@retry() 
def get_key_ratios(ticker: str) -> str: 
		"""Gets key valuation ratios from yfinance."""
		try:
			info = yf.Ticker(ticker).info
			metrics = ["**Key Metrics & Valuation;**"] 
			if info.get('marketCap'): metrics.append(f"- Market Cap: {info.get('marketcap'):,}")
			if info.get('trailingPE'): metrics.append(f"- P/E Ratio (TTM): {info.get('trailingPE'):.2f}")
			if len(metrics) <= 1:
				return "**Key Metrics & Valuation:**\nData unavailable from yfinance."
			return "\n".join(metrics)
		except Exception:
				return "**Key Metrics & Valuation:*\nData unavailable from yfinance."

#@retry() 
def get_income_statement(ticker: str) -> str:
	"""Gets a summary of the most recent quarter's income statement from yfinance."""
	try:
		stmt = yf.Ticker(ticker).quarterly_financials
		if stmt.empty:
			raise ValueError("Income Statement: Data unavailable")

		latest = stmt.iloc[:, 0]
		revenue = latest.get('Total Revenue')
		net_income = latest.get('Net Income')
		if revenue is None and net_income is None:
			return "Income Statement: Key data points missing"

		return (f"**Latest Quarter Income Statement:**\n"
				f"- Total Revenue: {revenue:,}\n"
				f"- Net Income: {net_income:,}")
	except Exception:
		return "Income Statement: Data unavailable"

#@retry() 
def get_balance_sheet(ticker: str) -> str:
	"""Gets a summary of the most recent quarter's balance sheet from yfinance."""
	try:
		balance = yf.Ticker(ticker).quarterly_balance_sheet
		if balance.empty:
			raise ValueError("Balance Sheet: Data unavailable")

		latest = balance.iloc[:, 0]
		total_assets = latest.get('Total Assets')
		total_liabilities = latest.get('Total Liabilities Net Minority Interest')
		if assets is None and liabilities is None:
			return "Balance Sheet: Key data points missing"

		return (f"**Balance Sheet:**\n"
				f"- Total Assets: {total_assets:,}\n"
				f"- Total Liabilities: {liabilities:,}")
	except Exception:
		return "Balance Sheet: Data unavailable"

# Import: from . import utils
# Usage: @utils.retry()

# Import: from .utils import retry
# Usage: @retry()


